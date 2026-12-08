"""The ``nhsdk`` command line.

    nhsdk build              build the agent game and stage its data
    nhsdk new BOT            create bots/BOT with a lab log and a starter script
    nhsdk start BOT          start BOT's game session in the background
    nhsdk state BOT          print what BOT sees right now
    nhsdk check SCRIPT       strict type check of a script, without running it
    nhsdk run BOT SCRIPT     type check SCRIPT, then run its main(game) on BOT
    nhsdk stop BOT           save BOT's game (S) and end the session
    nhsdk stop BOT --abandon end the session without saving
    nhsdk bug-report TEXT    report an SDK bug or rough edge (reports/inbox.md)
    nhsdk score [BOT|FILE]   score lives from evaluation logs
    nhsdk bench seeds SET    list a seed set (dev, heldout, calibration)
    nhsdk bench run BOT ...  benchmark mode: play seeds in order, one life each
    nhsdk bench verify DIR   check a benchmark run's log against its manifest
"""

from __future__ import annotations

import argparse
import datetime
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from types import ModuleType
from typing import TYPE_CHECKING

from .game import Game, GameOver
from .paths import Layout, layout
from .record import RunawayLoop, ending_lines
from .session import has_save, pid_file, recorded_seed, runtime_dir
from .wire import (
    AckNeed, ChunkAssembler, Closed, KeyNeed, Obs, Page, Stats, WireError,
    YnNeed, parse_record,
)

if TYPE_CHECKING:
    from .seeds import SeedSet

DEFAULT_MAX_IDLE = 500

SCRIPT_TEMPLATE = '''"""{bot}: first script. Run with: nhsdk run {bot} bots/{bot}/script.py"""

from nhsdk import Game


def main(game: Game) -> None:
    # The last line of the screen says what the game is waiting for and
    # which call answers it.  After any action, game.last says what it did
    # (time taken, movement, messages); helpers such as settle(game) and
    # travel(game, x, y) return a Result that says why they stopped.
    print(game.screen())
'''

LAB_LOG_TEMPLATE = """# {bot} lab log

Notes from each session: what you tried, what happened, what to try next.
Record what burned time, so the SDK and the knowledge base can improve.

## Session 1

- Goal:
- Observations:
- Next:
"""


def cmd_build(lay: Layout, args: argparse.Namespace) -> int:
    root = lay.root
    flags = ["WANT_WIN_AGENT=1", "WANT_DEFAULT=agent", "WANT_AGENT_STRICT=1"]
    if not lay.is_built() or args.force:
        hints = "linux.501" if sys.platform.startswith("linux") else "macOS.501"
        subprocess.run(["sh", "setup.sh", "hints/" + hints],
                       cwd=root / "sys" / "unix", check=True)
        subprocess.run(["make", "-j%d" % (os.cpu_count() or 2), *flags, "all"],
                       cwd=root, check=True)
    if not lay.is_staged() or args.force:
        shutil.rmtree(lay.data, ignore_errors=True)
        subprocess.run(["make", *flags, "AGENT_TEST_DATA=%s" % lay.data,
                        "agent-test-data"], cwd=root, check=True)
    print("agent build ready: %s" % lay.worker)
    return 0


def cmd_new(lay: Layout, args: argparse.Namespace) -> int:
    bot: str = args.bot
    if not bot.isalnum() or len(bot) > 24:
        print("bot names are letters and digits, at most 24", file=sys.stderr)
        return 2
    d = lay.bot(bot)
    d.mkdir(parents=True, exist_ok=True)
    for name, text in (("lab_log.md", LAB_LOG_TEMPLATE),
                       ("script.py", SCRIPT_TEMPLATE)):
        p = d / name
        if not p.exists():
            p.write_text(text.format(bot=bot))
    print("created %s" % d.relative_to(lay.root))
    return 0


def _alive(lay: Layout, bot: str) -> bool:
    try:
        with Game.connect(bot, lay=lay, timeout=5) as g:
            return not g.closed
    except (ConnectionError, TimeoutError):
        return False


def _wait_gone(lay: Layout, bot: str) -> None:
    sock = lay.socket(bot)
    for _ in range(100):
        if not sock.exists():
            return
        time.sleep(0.1)


def _bench_refusal(lay: Layout, bot: str, what: str) -> int | None:
    """In a benchmark run the runner starts and ends every life."""
    from .benchrun import describe_marker, marker_file, read_marker
    m = read_marker(lay, bot)
    if m is None:
        return None
    print("%s is in a benchmark run, which starts and ends every life "
          "itself, so `nhsdk %s` is refused. %s\n(Not in a run any more? "
          "Remove %s.)" % (bot, what, describe_marker(m), marker_file(lay, bot)),
          file=sys.stderr)
    return 2


def cmd_start(lay: Layout, args: argparse.Namespace) -> int:
    bot: str = args.bot
    refused = _bench_refusal(lay, bot, "start")
    if refused is not None:
        return refused
    if _alive(lay, bot):
        print("%s already has a running session" % bot)
        return 0
    if lost_session(lay, bot):
        print((LOST_SESSION % (bot, bot, bot)).split(" `nhsdk start")[0]
              + " Starting a new character.")
        pid_file(lay, bot).unlink(missing_ok=True)
    rt = runtime_dir(lay, bot)
    rt.mkdir(parents=True, exist_ok=True)
    restoring = has_save(lay, bot)
    seed: int | None = args.seed
    if seed is not None and not 0 <= seed < 2 ** 64:
        print("a seed is a whole number from 0 to 2**64-1", file=sys.stderr)
        return 2
    if restoring:
        saved = recorded_seed(lay, bot)
        if seed is not None and seed != saved:
            print("%s has a saved game, which restores with %s; start it "
                  "without --seed, or `nhsdk stop %s --abandon` after "
                  "restoring to begin a new one"
                  % (bot, "seed %d" % saved if saved is not None
                     else "no seed", bot), file=sys.stderr)
            return 2
        seed = saved
    turn_cap: int | None = args.turn_cap
    if turn_cap is not None:
        if restoring:
            print("%s has a saved game, which keeps the turn cap it started "
                  "with; start it without --turn-cap" % bot, file=sys.stderr)
            return 2
        if not 0 < turn_cap < 2 ** 64:
            print("a turn cap is a whole number from 1 to 2**64-1",
                  file=sys.stderr)
            return 2
    log = open(rt / "session.log", "a")
    env = dict(os.environ, NHSDK_ROOT=str(lay.root))
    env["PYTHONPATH"] = os.pathsep.join(
        [str(Path(__file__).resolve().parent.parent), env.get("PYTHONPATH", "")])
    cmd = [sys.executable, "-m", "nhsdk.session", bot]
    if seed is not None and not restoring:
        cmd += ["--seed", str(seed)]
    if turn_cap is not None:
        cmd += ["--turn-cap", str(turn_cap)]
    subprocess.Popen(cmd,
                     stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                     start_new_session=True, env=env)
    sock = lay.socket(bot)
    for _ in range(100):
        if sock.exists():
            break
        time.sleep(0.1)
    else:
        print("session did not start; see %s" % (rt / "session.log"), file=sys.stderr)
        return 1
    print("%s: %s session started%s"
          % (bot, "restored" if restoring else "new",
             "" if seed is None else ", seed %d" % seed))
    return cmd_state(lay, args)


def final_messages(lay: Layout, bot: str, count: int = 15) -> list[str]:
    """The last messages of the bot's most recent episode, from its transcript.

    Reads only the end of the transcript, so it stays quick for long runs.
    """
    path = runtime_dir(lay, bot) / "transcript.jsonl"
    if not path.is_file():
        return []
    with open(path, "rb") as f:
        f.seek(0, os.SEEK_END)
        size = f.tell()
        f.seek(max(0, size - 4 * 1024 * 1024))
        tail = f.read().decode("utf-8", "replace").splitlines()
    recs: list[dict[str, object]] = []
    for line in tail:
        if not line.startswith("< "):
            continue
        try:
            rec = json.loads(line[2:])
        except ValueError:
            continue
        if isinstance(rec, dict):
            if rec.get("type") == "hello":
                recs = []
            recs.append(rec)
    seen: set[int] = set()
    texts: list[str] = []
    windows: dict[str, list[str]] = {}   # text pages since the command prompt
    order: list[str] = []
    closed = False
    asm = ChunkAssembler()
    for rec in recs:
        try:
            done = asm.feed(rec)
        except (WireError, KeyError, ValueError):
            asm = ChunkAssembler()
            continue
        for whole in done:
            try:
                parsed = parse_record(whole)
            except (WireError, KeyError, ValueError, TypeError):
                continue
            if isinstance(parsed, Obs):
                for m in parsed.messages:
                    if m.e not in seen:
                        seen.add(m.e)
                        texts.append(m.text)
                need = parsed.need
                if isinstance(need, KeyNeed) and need.kind == "command":
                    windows, order = {}, []
            elif isinstance(parsed, Page):
                if parsed.content not in windows:
                    order.append(parsed.content)
                windows.setdefault(parsed.content, []).extend(
                    r.text for r in parsed.rows)
            elif isinstance(parsed, Closed):
                closed = True
    if closed:
        shown = ["\n".join(windows[c]) for c in order
                 if "\n".join(windows[c]).strip()]
        texts += ending_lines(shown[-1:])
    return texts[-count:]


def _bench_line(lay: Layout, bot: str) -> str | None:
    from .benchrun import describe_marker, read_marker
    m = read_marker(lay, bot)
    return None if m is None else describe_marker(m)


def lost_session(lay: Layout, bot: str) -> bool:
    """The bot's session process died without ending the episode or saving.

    A session removes its process-id file when it ends.  One left behind
    with no live process means the session was killed (a usage limit that
    stops the agent, a crash, a reboot): the game was not saved, and the
    character is gone.
    """
    if not pid_file(lay, bot).is_file() or has_save(lay, bot):
        return False
    return not session_pids(lay, bot)


LOST_SESSION = ("%s: the session died without saving (its process is gone, "
                "which a usage limit, a crash or a reboot does); the character "
                "is lost. `nhsdk start %s` makes a new one. Save with `nhsdk "
                "stop %s` before you stop playing.")


def _no_session(lay: Layout, bot: str) -> int:
    if lost_session(lay, bot):
        print(LOST_SESSION % (bot, bot, bot))
        return 1
    bench = _bench_line(lay, bot)
    if bench is not None:
        print("%s has no running session.  %s" % (bot, bench))
    else:
        print("%s has no running session. `nhsdk start %s` restores its "
              "save or makes a new character." % (bot, bot))
    last = final_messages(lay, bot)
    if last:
        print("The last episode's final messages:")
        for t in last:
            print("  | " + t)
    return 1


def cmd_state(lay: Layout, args: argparse.Namespace) -> int:
    try:
        g = Game.connect(args.bot, lay=lay)
    except ConnectionError:
        return _no_session(lay, args.bot)
    with g:
        bench = _bench_line(lay, args.bot)
        if bench is not None:
            print(bench)
        print(g.screen())
        if g.closed:
            last = final_messages(lay, args.bot)
            if last:
                print("The episode has closed. Its final messages:")
                for t in last:
                    print("  | " + t)
    return 0


def typecheck(lay: Layout, script: Path, cache_key: str) -> bool:
    if shutil.which("mypy") is None:
        print("mypy is not installed (pip install mypy), or pass --no-check",
              file=sys.stderr)
        return False
    env = dict(os.environ, MYPYPATH=str(lay.root / "sdk"))
    # One cache per bot: two bots with a lib.py in one cache collide
    # (b2op1 got 'Module "lib" has no attribute' after a clean check).
    r = subprocess.run(["mypy", "--strict", "--no-error-summary",
                        "--cache-dir", str(lay.state / "mypy" / cache_key),
                        str(script)],
                       env=env)
    return r.returncode == 0


def cmd_check(lay: Layout, args: argparse.Namespace) -> int:
    script = Path(args.script).resolve()
    return 0 if typecheck(lay, script, script.parent.name) else 1


def load_script(script: Path) -> ModuleType | None:
    """Import a bot script as the module ``nhsdk_script``.

    The module is registered in ``sys.modules`` before it runs, as a normal
    import would be, so code that looks its own module up while loading
    (``@dataclass``, ``typing.get_type_hints``, pickling) works.  The
    script's folder goes on ``sys.path`` so it can import its neighbours.
    """
    name = "nhsdk_script"
    spec = importlib.util.spec_from_file_location(name, script)
    if spec is None or spec.loader is None:
        return None
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(script.parent))
    sys.modules[name] = mod
    try:
        spec.loader.exec_module(mod)
    except BaseException:
        del sys.modules[name]
        raise
    return mod


def cmd_run(lay: Layout, args: argparse.Namespace) -> int:
    script = Path(args.script).resolve()
    if not args.no_check and not typecheck(lay, script, args.bot):
        print("type check failed; the game was not touched", file=sys.stderr)
        return 1
    mod = load_script(script)
    if mod is None:
        print("cannot load %s" % script, file=sys.stderr)
        return 2
    entry = getattr(mod, "main", None)
    if entry is None:
        print("%s defines no main(game)" % script, file=sys.stderr)
        return 2
    try:
        g = Game.connect(args.bot, lay=lay,
                         max_idle=args.max_idle if args.max_idle > 0 else None)
    except ConnectionError:
        return _no_session(lay, args.bot)
    status = 0
    started = time.time()
    first = g.obs.stats
    error: str | None = None
    with g:
        try:
            entry(g)
        except GameOver as e:
            error = "GameOver: %s" % e
            print("game over: %s" % e)
        except RunawayLoop as e:
            error = "RunawayLoop"
            print("run stopped: %s" % e)
            print("(raise the bound with --max-idle N, or 0 for none)")
            status = 3
        except BaseException as e:
            error = "%s: %s" % (type(e).__name__, e)
            raise
        finally:
            if g.dying:
                # the hero died: answer the end-of-game questions so the
                # tombstone is read and the next `nhsdk start` is a new life
                g.finish()
                print("The hero died. %s" % (" / ".join(g.ending) or "(no ending text)"))
            _log_run(lay, args.bot, script, g, first, started, status, error)
            print("--- after the script ---")
            if g.closed:
                print("The episode has closed. Its last messages:")
                for m in g.log.last(15):
                    print("  | " + m.text)
            else:
                print(g.screen())
    return status


def runs_log(lay: Layout, bot: str) -> Path:
    return runtime_dir(lay, bot) / "runs.jsonl"


def _log_run(lay: Layout, bot: str, script: Path, g: Game, first: Stats,
             started: float, status: int, error: str | None) -> None:
    """Append one line about this run to ``runs.jsonl`` (``nhsdk runs BOT``).

    Counts every ``nhsdk run`` exactly, so a report says how many runs a bot
    made instead of estimating.  Holds nothing a player cannot see (no seed).
    """
    after = g.obs.stats if g._obs is not None else first
    rec = {
        "at": datetime.datetime.now(datetime.timezone.utc).isoformat(
            timespec="seconds"),
        "script": script.name, "status": status, "error": error,
        "seconds": round(time.time() - started, 1), "actions": g.actions,
        "turn_before": first.time, "turn_after": after.time,
        "depth": after.depth, "hp": after.hp, "closed": g.closed,
        "character": g.character,
    }
    try:
        with open(runs_log(lay, bot), "a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")
    except OSError:
        pass


def cmd_runs(lay: Layout, args: argparse.Namespace) -> int:
    """Count and list the bot's ``nhsdk run`` calls from its run log."""
    path = runs_log(lay, args.bot)
    if not path.is_file():
        print("%s has no recorded runs" % args.bot)
        return 0
    recs: list[dict[str, object]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if isinstance(rec, dict):
            recs.append(rec)
    chars = {str(r.get("character")) for r in recs}
    print("%s: %d runs, %d actions, %d characters, %d scripts raised or "
          "stopped" % (args.bot, len(recs),
                       sum(int(str(r.get("actions") or 0)) for r in recs),
                       len(chars), sum(1 for r in recs if r.get("error"))))
    for r in recs[-args.last:]:
        print("  %s  %-18s T:%s->%s  Dlvl:%s  %s actions  %ss%s" % (
            r["at"], r["script"], r["turn_before"], r["turn_after"], r["depth"],
            r["actions"], r["seconds"],
            "  [%s]" % r["error"] if r.get("error") else ""))
    return 0


def _git_commit(root: Path) -> str:
    try:
        r = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=root,
                           capture_output=True, text=True, timeout=10)
        return r.stdout.strip() or "unknown"
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def cmd_bug_report(lay: Layout, args: argparse.Namespace) -> int:
    text = " ".join(args.text).strip()
    if not text:
        print("say what went wrong: nhsdk bug-report \"...\"", file=sys.stderr)
        return 2
    inbox = lay.root / "reports" / "inbox.md"
    inbox.parent.mkdir(parents=True, exist_ok=True)
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime(
        "%Y-%m-%d %H:%M UTC")
    head = "- %s, commit %s%s:" % (stamp, _git_commit(lay.root),
                                    ", bot %s" % args.bot if args.bot else "")
    body = "\n".join("  " + line for line in text.splitlines())
    # One write in append mode, so reports from parallel bots do not mix.
    with open(inbox, "a", encoding="utf-8") as f:
        f.write(head + "\n" + body + "\n")
    print("reported to %s. Keep going with your goal." % inbox.relative_to(lay.root))
    return 0


def cmd_stop(lay: Layout, args: argparse.Namespace) -> int:
    bot: str = args.bot
    refused = _bench_refusal(lay, bot, "stop")
    if refused is not None:
        return refused
    if not _alive(lay, bot):
        print("%s has no running session" % bot)
        return 0
    if args.abandon:
        if not pid_kill(lay, bot):
            print("%s: no session process found to end" % bot, file=sys.stderr)
            return 1
        _wait_gone(lay, bot)
        if _alive(lay, bot):
            print("%s: the session is still running" % bot, file=sys.stderr)
            return 1
        print("%s: session ended without saving" % bot)
        return 0
    with Game.connect(bot, lay=lay) as g:
        if not isinstance(g.need, KeyNeed) or g.need.kind != "command":
            print("not at a command prompt; finish the current prompt, or "
                  "use --abandon", file=sys.stderr)
            return 1
        g.press("S")
        while not g.closed:
            need = g.need
            if isinstance(need, YnNeed):
                g.press("y")
            elif isinstance(need, AckNeed):
                g.ack()
            else:
                print("unexpected prompt while saving: %r" % (need,), file=sys.stderr)
                return 1
    _wait_gone(lay, bot)
    print("%s: saved" % bot if has_save(lay, bot) else "%s: closed, but no save appeared" % bot)
    return 0


def session_pids(lay: Layout, bot: str) -> list[int]:
    """The process ids of the bot's running session.

    The session records its own id when it starts.  Sessions started before
    that file existed are found by their command line, ``nhsdk.session BOT``
    with or without ``--seed N`` after it.
    """
    try:
        pid = int(pid_file(lay, bot).read_text().strip())
    except (OSError, ValueError):
        pid = 0
    if pid > 0 and _is_session(pid, bot):
        return [pid]
    out = subprocess.run(["pgrep", "-f", r"nhsdk\.session %s( |$)" % bot],
                         capture_output=True, text=True).stdout.split()
    return [int(p) for p in out if p.isdigit()]


def _is_session(pid: int, bot: str) -> bool:
    """Whether ``pid`` is still this bot's session (ids are reused)."""
    out = subprocess.run(["ps", "-p", str(pid), "-o", "command="],
                         capture_output=True, text=True).stdout.split()
    return "nhsdk.session" in out and bot in out


def pid_kill(lay: Layout, bot: str) -> bool:
    """Ask the bot's session to end; False when no session process was found."""
    pids = session_pids(lay, bot)
    for pid in pids:
        try:
            os.kill(pid, 15)
        except OSError:
            pass
    return bool(pids)


def bench_held() -> int:
    from .bench import BENCH_HELD
    return BENCH_HELD


def cmd_score(lay: Layout, args: argparse.Namespace) -> int:
    """Score lives from evaluation logs: a bot's, a file, or every bot's."""
    from . import bench

    targets: list[str] = args.targets
    paths: list[Path] = []
    if not targets:
        d = lay.state / "eval"
        paths = sorted(d.glob("*.jsonl")) if d.is_dir() else []
    for t in targets:
        p = Path(t)
        paths.append(p if p.suffix == ".jsonl" or p.is_file()
                     else lay.eval_log(t))
    lives: list[bench.Life] = []
    for p in paths:
        if not p.is_file():
            print("no evaluation log at %s" % p, file=sys.stderr)
            return 1
        lives += bench.read_log(p)
    ladder = tuple(args.ladder.split(",")) if args.ladder \
        else bench.DEFAULT_RUNGS
    held: int | None = args.held if args.held > 0 else None
    summary = bench.summarize(lives, ladder=ladder, at=args.at, held=held)
    if args.json:
        out = dict(summary)
        for k in ("balrog", "balrog_plain", "rungs", "max_depth"):
            m = summary[k]
            out[k] = {"mean": m.mean, "low": m.low, "high": m.high, "n": m.n}
        print(json.dumps(out, indent=1))
        return 0
    print("%-28s %-6s %-8s %6s %5s %4s %3s %7s %7s  %s"
          % ("life", "seed", "status", "turns", "dlvl", "held", "xl", "score",
             "plain", "rungs / end"))
    for r in summary["rows"]:
        end = r["killer"] or r["how"] or ""
        if r["helpless"]:
            end += ", while " + r["helpless"]
        print("%-28s %-6s %-8s %6d %5d %4d %3d %7.4f %7.4f  %s%s"
              % (r["life"][-28:],
                 "-" if r.get("seed") is None else r["seed"], r["status"], r["turns"], r["max_depth"],
                 r["held_depth"], r["max_xl"], r["balrog"],
                 r["balrog_plain"], ",".join(r["rungs"]) or "-",
                 "  (" + end + ")" if end else ""))
    print()
    print("lives scored: %d%s" % (summary["lives"],
          "  (%d still saved, not scored)" % summary["still_saved"]
          if summary["still_saved"] else ""))
    caps = summary["turn_caps"]
    if caps and caps != [bench.BENCH_TURN_CAP]:
        print("turn caps: %s (the benchmark uses %d; 0 means none)"
              % (", ".join(str(c) for c in caps), bench.BENCH_TURN_CAP))
    print("score per life (BALROG, %s): %s"
          % ("held depth, %d turns" % held if held else "plain depth",
             summary["balrog"]))
    if held:
        print("plain BALROG per life:    %s" % summary["balrog_plain"])
    print("ladder rungs per life:    %s" % summary["rungs"])
    print("deepest level per life:   %s" % summary["max_depth"])
    print("by life position: %s" % ", ".join(
        "%d: %.4f (n=%d)" % (p, v, summary["by_position_n"][p])
        for p, v in summary["by_position"].items()))
    print("how lives ended: %s" % ", ".join(
        "%s %d" % kv for kv in summary["causes"].items()))
    print("helpless share of deaths: %.0f%%" % (100 * summary["helpless_share"]))
    return 0


def _seed_set_from(args: argparse.Namespace) -> "SeedSet":
    from .seeds import read_key, seed_set
    key = read_key(Path(args.key_file) if args.key_file else None) \
        if args.set == "heldout" else None
    return seed_set(args.set, key, args.size)


def cmd_bench_seeds(lay: Layout, args: argparse.Namespace) -> int:
    """List a seed set.  Held-out seeds print only with --show."""
    try:
        ss = _seed_set_from(args)
    except (LookupError, ValueError, OSError) as e:
        print(e, file=sys.stderr)
        return 2
    print("set %s: %d seeds, %d groups of up to 5%s"
          % (ss.name, len(ss), ss.groups,
             ", key sha256 %s" % ss.key_fingerprint
             if ss.key_fingerprint else ""))
    if ss.name == "heldout" and not args.show:
        print("(held-out seeds are secret; --show prints them)")
        return 0
    groups = [args.group] if args.group is not None else range(ss.groups)
    for k in groups:
        try:
            print("group %d: %s" % (k, " ".join(str(x) for x in ss.group(k))))
        except ValueError as e:
            print(e, file=sys.stderr)
            return 2
    return 0


def cmd_bench_run(lay: Layout, args: argparse.Namespace) -> int:
    from . import benchrun
    from .bench import BENCH_TURN_CAP
    try:
        if args.seeds_file:
            spec = benchrun.RunSpec(
                benchrun.read_seeds_file(Path(args.seeds_file)),
                name=args.name or "file", group=args.group)
        else:
            if args.set is None or args.group is None:
                print("give --seeds-file, or --set and --group",
                      file=sys.stderr)
                return 2
            ss = _seed_set_from(args)
            spec = benchrun.RunSpec(ss.group(args.group), name=ss.name,
                                    group=args.group,
                                    key_fingerprint=ss.key_fingerprint)
    except (LookupError, ValueError, OSError) as e:
        print(e, file=sys.stderr)
        return 2
    spec.turn_cap = args.turn_cap or BENCH_TURN_CAP
    try:
        return benchrun.run(args.bot, spec, Path(args.private), lay=lay,
                            socket_mode=int(args.socket_mode, 8),
                            gap=args.gap)
    except (FileExistsError, RuntimeError, ValueError) as e:
        print(e, file=sys.stderr)
        return 2


def cmd_bench_verify(lay: Layout, args: argparse.Namespace) -> int:
    from . import benchrun
    from .bench import BENCH_HELD
    private = Path(args.private)
    try:
        v = benchrun.verify(private)
    except (OSError, ValueError, KeyError) as e:
        print("cannot read the run in %s: %s" % (private, e), file=sys.stderr)
        return 2
    score = benchrun.run_score(v, BENCH_HELD)
    if args.json:
        print(json.dumps({"ok": v.ok, "problems": v.problems,
                          "played": v.played, "unplayed": v.unplayed,
                          "score": score}, indent=1))
    else:
        print("lives played: %d, not reached: %d" % (v.played,
                                                     len(v.unplayed)))
        for p in v.problems:
            print("problem: " + p)
        print("run score (BALROG per life, held depth %d turns, lives not "
              "reached count zero): %.4f" % (BENCH_HELD, score))
        print("verified" if v.ok else "NOT verified")
    return 0 if v.ok else 1


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="nhsdk", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--force", action="store_true")
    for name in ("new", "state"):
        sub.add_parser(name).add_argument("bot")
    rn = sub.add_parser("runs", help="count and list a bot's recorded runs")
    rn.add_argument("bot")
    rn.add_argument("--last", type=int, default=10, help="how many to list")
    st = sub.add_parser("start")
    st.add_argument("bot")
    st.add_argument("--seed", type=int, default=None,
                    help="start a new game from this seed (0 to 2**64-1); "
                    "the same seed and the same actions give the same game")
    st.add_argument("--turn-cap", type=int, default=None,
                    help="end the new game's life after this many turns, "
                    "alive; the life is recorded as it stands (the "
                    "benchmark uses 5000)")
    c = sub.add_parser("check")
    c.add_argument("script")
    r = sub.add_parser("run")
    r.add_argument("bot")
    r.add_argument("script")
    r.add_argument("--no-check", action="store_true")
    r.add_argument("--max-idle", type=int, default=DEFAULT_MAX_IDLE,
                   help="stop the run after this many actions in a row pass "
                        "no game time (0: no bound; default %d)"
                        % DEFAULT_MAX_IDLE)
    br = sub.add_parser("bug-report")
    br.add_argument("text", nargs="+")
    br.add_argument("--bot", default=None)
    sc = sub.add_parser("score", help="score lives from evaluation logs")
    sc.add_argument("targets", nargs="*",
                    help="bot names or .jsonl files (default: every bot)")
    sc.add_argument("--json", action="store_true")
    sc.add_argument("--at", type=int, default=None,
                    help="score each life as it stood at this turn")
    sc.add_argument("--held", type=int, default=bench_held(),
                    help="count a level for depth only once the hero lived "
                    "this many more turns (default %d, the benchmark's "
                    "headline; 0 for plain BALROG depth)" % bench_held())
    sc.add_argument("--ladder", default=None,
                    help="comma-separated rungs (default: %s)"
                    % ",".join(("rank2", "rank3", "minetown", "oracle",
                                "sokoban", "soko_prize", "mines_prize",
                                "medusa")))
    s = sub.add_parser("stop")
    s.add_argument("bot")
    s.add_argument("--abandon", action="store_true")
    from . import harbor
    harbor.add_arguments(sub.add_parser(
        "harbor", help="NH-Bench as Harbor tasks (doc/nh-sdk/harbor.md)"))
    bn = sub.add_parser("bench", help="benchmark mode and seed sets")
    bsub = bn.add_subparsers(dest="bench_cmd", required=True)

    def set_args(q: argparse.ArgumentParser, required: bool) -> None:
        q.add_argument("--set", required=required,
                       choices=("dev", "heldout", "calibration"))
        q.add_argument("--group", type=int, default=None,
                       help="the group of five seeds (0-based)")
        q.add_argument("--key-file", default=None,
                       help="the held-out key (else $NHBENCH_KEY_FILE or "
                       "$NHBENCH_KEY)")
        q.add_argument("--size", type=int, default=None,
                       help="seeds in the set (default: the standard size)")

    bs = bsub.add_parser("seeds", help="list a seed set")
    bs.add_argument("set", choices=("dev", "heldout", "calibration"))
    bs.add_argument("--group", type=int, default=None)
    bs.add_argument("--key-file", default=None)
    bs.add_argument("--size", type=int, default=None)
    bs.add_argument("--show", action="store_true",
                    help="print held-out seeds (secret)")
    brn = bsub.add_parser("run", help="play seeds in order as BOT, one life "
                          "each; the bot attaches with nhsdk state/run")
    brn.add_argument("bot")
    set_args(brn, False)
    brn.add_argument("--seeds-file", default=None,
                     help="one seed per line, instead of --set/--group")
    brn.add_argument("--name", default=None,
                     help="label for a --seeds-file run in its manifest")
    brn.add_argument("--private", required=True,
                     help="a new folder for the run's secrets: saves, "
                     "episodes, the evaluation log and the manifest")
    brn.add_argument("--turn-cap", type=int, default=None,
                     help="turns per life (default: the benchmark's 5000)")
    brn.add_argument("--socket-mode", default="600",
                     help="octal permission bits of the bot's socket "
                     "(666 or 660 when the bot runs as another user)")
    brn.add_argument("--gap", type=float, default=1.0,
                     help="seconds between one life's end and the next")
    bv = bsub.add_parser("verify", help="check a run against its manifest")
    bv.add_argument("private")
    bv.add_argument("--json", action="store_true")
    args = p.parse_args(argv)
    if args.cmd == "harbor":
        return harbor.run_command(args)
    lay = layout()
    if args.cmd == "bench":
        return {"seeds": cmd_bench_seeds, "run": cmd_bench_run,
                "verify": cmd_bench_verify}[args.bench_cmd](lay, args)
    handler = {"build": cmd_build, "new": cmd_new, "start": cmd_start,
               "state": cmd_state, "check": cmd_check, "run": cmd_run,
               "stop": cmd_stop, "bug-report": cmd_bug_report,
               "score": cmd_score, "runs": cmd_runs}[args.cmd]
    return handler(lay, args)


if __name__ == "__main__":
    sys.exit(main())
