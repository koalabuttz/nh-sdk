"""The ``nhsdk`` command line.

    nhsdk build              build the agent game and stage its data
    nhsdk new BOT            create bots/BOT with a lab log and a starter script
    nhsdk start BOT          start BOT's game session in the background
    nhsdk state BOT          print what BOT sees right now
    nhsdk check SCRIPT       strict type check of a script, without running it
    nhsdk run BOT SCRIPT     type check SCRIPT, then run its main(game) on BOT
    nhsdk stop BOT           save BOT's game (S) and end the session
    nhsdk stop BOT --abandon end the session without saving
"""

from __future__ import annotations

import argparse
import importlib.util
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from .game import Game, GameOver
from .paths import Layout, layout
from .session import has_save, runtime_dir
from .wire import AckNeed, KeyNeed, YnNeed

SCRIPT_TEMPLATE = '''"""{bot}: first script. Run with: nhsdk run {bot} bots/{bot}/script.py"""

from nhsdk import Game


def main(game: Game) -> None:
    print(game.screen())
    need = game.need
    if need is None:
        return
    # The game is waiting on you. need.kind says what it wants:
    # command/key/direction -> game.press("h"); yn -> game.press("y");
    # menu -> game.select([...]) after game.menu_rows(); ack -> game.ack();
    # line/extcmd -> game.type("..."); position -> game.position(x, y).
    print("waiting for:", need)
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


def cmd_start(lay: Layout, args: argparse.Namespace) -> int:
    bot: str = args.bot
    if _alive(lay, bot):
        print("%s already has a running session" % bot)
        return 0
    rt = runtime_dir(lay, bot)
    rt.mkdir(parents=True, exist_ok=True)
    restoring = has_save(lay, bot)
    log = open(rt / "session.log", "a")
    env = dict(os.environ, NHSDK_ROOT=str(lay.root))
    env["PYTHONPATH"] = os.pathsep.join(
        [str(Path(__file__).resolve().parent.parent), env.get("PYTHONPATH", "")])
    subprocess.Popen([sys.executable, "-m", "nhsdk.session", bot],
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
    print("%s: %s session started" % (bot, "restored" if restoring else "new"))
    return cmd_state(lay, args)


def cmd_state(lay: Layout, args: argparse.Namespace) -> int:
    with Game.connect(args.bot, lay=lay) as g:
        if g.closed:
            print("(the episode has closed)")
        print(g.screen())
    return 0


def typecheck(lay: Layout, script: Path) -> bool:
    if shutil.which("mypy") is None:
        print("mypy is not installed (pip install mypy), or pass --no-check",
              file=sys.stderr)
        return False
    env = dict(os.environ, MYPYPATH=str(lay.root / "sdk"))
    r = subprocess.run(["mypy", "--strict", "--no-error-summary",
                        "--cache-dir", str(lay.state / "mypy"), str(script)],
                       env=env)
    return r.returncode == 0


def cmd_check(lay: Layout, args: argparse.Namespace) -> int:
    return 0 if typecheck(lay, Path(args.script)) else 1


def cmd_run(lay: Layout, args: argparse.Namespace) -> int:
    script = Path(args.script).resolve()
    if not args.no_check and not typecheck(lay, script):
        print("type check failed; the game was not touched", file=sys.stderr)
        return 1
    spec = importlib.util.spec_from_file_location("nhsdk_script", script)
    if spec is None or spec.loader is None:
        print("cannot load %s" % script, file=sys.stderr)
        return 2
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(script.parent))
    spec.loader.exec_module(mod)
    entry = getattr(mod, "main", None)
    if entry is None:
        print("%s defines no main(game)" % script, file=sys.stderr)
        return 2
    with Game.connect(args.bot, lay=lay) as g:
        try:
            entry(g)
        except GameOver as e:
            print("game over: %s" % e)
        finally:
            print("--- after the script ---")
            print(g.screen())
    return 0


def cmd_stop(lay: Layout, args: argparse.Namespace) -> int:
    bot: str = args.bot
    if not _alive(lay, bot):
        print("%s has no running session" % bot)
        return 0
    if args.abandon:
        pid_kill(lay, bot)
        _wait_gone(lay, bot)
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


def pid_kill(lay: Layout, bot: str) -> None:
    out = subprocess.run(["pgrep", "-f", "nhsdk.session %s$" % bot],
                         capture_output=True, text=True).stdout.split()
    for pid in out:
        try:
            os.kill(int(pid), 15)
        except OSError:
            pass


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="nhsdk", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--force", action="store_true")
    for name in ("new", "start", "state"):
        sub.add_parser(name).add_argument("bot")
    c = sub.add_parser("check")
    c.add_argument("script")
    r = sub.add_parser("run")
    r.add_argument("bot")
    r.add_argument("script")
    r.add_argument("--no-check", action="store_true")
    s = sub.add_parser("stop")
    s.add_argument("bot")
    s.add_argument("--abandon", action="store_true")
    args = p.parse_args(argv)
    lay = layout()
    handler = {"build": cmd_build, "new": cmd_new, "start": cmd_start,
               "state": cmd_state, "check": cmd_check, "run": cmd_run,
               "stop": cmd_stop}[args.cmd]
    return handler(lay, args)


if __name__ == "__main__":
    sys.exit(main())
