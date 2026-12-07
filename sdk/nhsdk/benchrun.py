"""Benchmark mode: play a list of seeds as one bot, one life each.

``nhsdk bench run`` (or :func:`run`) is the trusted side of an NH-Bench
session.  It starts every life itself and the bot only ever attaches to the
socket, as in ordinary play, so the bot cannot choose, learn or replay a
seed:

- Lives are played in the list's order, one per seed, each with the turn cap
  (:data:`nhsdk.bench.BENCH_TURN_CAP`, 5,000).  The runner creates the
  fixed character (:data:`CHARACTER`) before the bot sees the game, and
  starts the next seed's life as soon as one ends.  A save made with ``S``
  is restored at once: the life goes on, and the save never leaves the
  private folder, so it cannot be copied and restored to retry.
- Everything that names a seed stays in the private folder: the saved game,
  the episode roots, the evaluation log (``eval.jsonl``) and the run's
  manifest (``run.json``, with the seed and life label of every life).  The
  bot's runtime folder gets the character id, the player's-view transcript
  and ``bench.json`` (which life of how many, the cap, whether a life is
  being played), and no seed file, so ``game.seed`` is None.
- ``nhsdk start`` and ``nhsdk stop`` refuse a bot while ``bench.json``
  exists.

That keeps an honest bot honest.  Against a bot that would cheat, the run
must also keep the private folder out of its reach: run the runner as a
user the bot cannot become, with the private folder mode 0700, and give
the bot the socket only (``socket_mode``).  ``doc/nh-sdk/benchmark.md``
says how.

:func:`verify` checks a finished run against its manifest: every life
started from the expected seed with the expected cap and character, in
order, and no other game wrote to the log.
"""

from __future__ import annotations

import functools
import json
import os
import signal
import socket
import sys
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .bench import BENCH_HELD, BENCH_TURN_CAP, Life, balrog, read_log
from .game import Game
from .paths import Layout, layout
from .session import (
    Session, recorded_character, runtime_dir, save_present,
)
from .wire import AckNeed, KeyNeed, MenuNeed, YnNeed

#: The benchmark's character, fixed for v1 to cut variance: the strongest
#: starting role, as in playtest batches 3 and 4.
CHARACTER = {"role": "Valkyrie", "race": "human", "gender": "female",
             "align": "lawful"}

MANIFEST = "run.json"
EVAL_LOG = "eval.jsonl"


def marker_file(lay: Layout, bot: str) -> Path:
    """``bench.json`` in the bot's runtime folder: the run's public state."""
    return runtime_dir(lay, bot) / "bench.json"


def read_marker(lay: Layout, bot: str) -> dict[str, Any] | None:
    """The bot's benchmark state, or None when it is not in a run."""
    try:
        m = json.loads(marker_file(lay, bot).read_text())
    except (OSError, ValueError):
        return None
    return m if isinstance(m, dict) else None


def describe_marker(m: dict[str, Any]) -> str:
    """One line for people and bots: where the run stands."""
    life, lives, cap = m.get("life"), m.get("lives"), m.get("turn_cap")
    state = m.get("state")
    if state == "over":
        return ("Benchmark run: over; all %s lives have been played."
                % lives)
    if state == "stopped":
        return ("Benchmark run: stopped during life %s of %s; no more lives "
                "will start." % (life, lives))
    if state == "failed":
        return ("Benchmark run: stopped by an error in life %s of %s; "
                "no more lives will start." % (life, lives))
    if state == "between":
        return ("Benchmark run: life %s of %s has ended; the next life "
                "starts in a moment (`nhsdk state` again)." % (life, lives))
    return ("Benchmark run: life %s of %s, one life per game, ending alive "
            "after turn %s." % (life, lives, cap))


def _listening(path: Path) -> bool:
    """Whether a session answers on the socket (a stale file does not)."""
    if not path.exists():
        return False
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        s.connect(str(path))
        return True
    except OSError:
        return False
    finally:
        s.close()


def _write_json(path: Path, obj: object, mode: int) -> None:
    tmp = path.with_name("." + path.name + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1) + "\n")
    os.chmod(tmp, mode)
    os.replace(tmp, path)


# ---- the character -----------------------------------------------------

class SetupError(RuntimeError):
    """Character creation met a request it does not know."""


def _bare(text: str) -> str:
    t = text.strip().lower()
    for article in ("a ", "an ", "the "):
        if t.startswith(article):
            return t[len(article):]
    return t


def create_character(game: Game) -> None:
    """Answer character creation for :data:`CHARACTER`, decline the
    tutorial, and stop at the first command prompt."""
    wants = (CHARACTER["role"], CHARACTER["race"], CHARACTER["gender"],
             CHARACTER["align"], "Yes; start game", "No, just start play")
    for _ in range(100):
        if game.closed:
            raise SetupError("the game closed during character creation")
        need = game.need
        if isinstance(need, KeyNeed) and need.kind == "command":
            return
        if isinstance(need, YnNeed):
            if "pick" in need.prompt and "for you" in need.prompt:
                game.press("n")
            else:
                raise SetupError("unexpected question: %s" % need.prompt)
        elif isinstance(need, AckNeed):
            game.ack()
        elif isinstance(need, MenuNeed):
            rows = [_bare(r.text) for r in game.menu_rows() if r.selectable]
            for want in wants:
                if any(t == want.lower() or t.startswith(want.lower() + ",")
                       for t in rows):
                    game.select(want)
                    break
            else:
                raise SetupError("unexpected menu: %s" % " / ".join(rows))
        else:
            raise SetupError("unexpected request: %r" % (need,))
    raise SetupError("character creation did not finish")


def check_character(game: Game) -> None:
    """Fail unless the hero is the benchmark's character (the status
    line's title is the Valkyrie's first rank)."""
    title = game.obs.stats.title or ""
    if "Stripling" not in title:
        raise SetupError("the new hero is not a Valkyrie: %r" % title)


def _prelude(game: Game) -> None:
    create_character(game)
    check_character(game)


# ---- the run -----------------------------------------------------------

@dataclass(slots=True)
class RunSpec:
    """What a run plays.  ``name`` and ``key_fingerprint`` only label it."""
    seeds: tuple[int, ...]
    name: str = "custom"
    group: int | None = None
    key_fingerprint: str | None = None
    turn_cap: int = BENCH_TURN_CAP


def run(bot: str, spec: RunSpec, private: Path, *,
        lay: Layout | None = None, socket_mode: int = 0o600,
        gap: float = 1.0, log: Any = None) -> int:
    """Play every seed of ``spec`` as ``bot``, one life each, in order.

    Returns 0 when every life was played, 1 when the run was stopped.
    ``private`` must be new or empty: a run never continues another one.
    """
    lay = lay or layout()
    out = log if log is not None else sys.stdout
    if not spec.seeds:
        raise ValueError("a run needs at least one seed")
    private = private.resolve()
    if private.exists() and any(private.iterdir()):
        raise FileExistsError("%s is not empty: a benchmark run never "
                              "continues or repeats another" % private)
    private.mkdir(parents=True, exist_ok=True)
    os.chmod(private, 0o700)
    if _listening(lay.socket(bot)):
        raise RuntimeError("%s already has a session running; stop it first"
                           % bot)
    marker = marker_file(lay, bot)
    marker.parent.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, Any] = {
        "bot": bot, "set": spec.name, "group": spec.group,
        "key_fingerprint": spec.key_fingerprint, "turn_cap": spec.turn_cap,
        "character": CHARACTER,
        "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "finished": None,
        "lives": [{"index": i, "seed": s, "life": None, "status": "pending",
                   "episodes": 0} for i, s in enumerate(spec.seeds)],
    }
    _write_json(private / MANIFEST, manifest, 0o600)

    stopping = False

    def stop(*_: object) -> None:
        nonlocal stopping
        stopping = True

    def public(life: int, state: str) -> None:
        _write_json(marker, {"life": life, "lives": len(spec.seeds),
                             "turn_cap": spec.turn_cap, "state": state,
                             "pid": os.getpid()}, 0o644)

    main_thread = threading.current_thread() is threading.main_thread()
    old = signal.signal(signal.SIGTERM, stop) if main_thread else None
    try:
        for i, seed in enumerate(spec.seeds):
            if stopping:
                break
            entry = manifest["lives"][i]
            public(i + 1, "starting")
            first = True
            while not stopping:
                s = Session(lay, bot, seed if first else None,
                            spec.turn_cap if first else None,
                            private=private,
                            prelude=_prelude if first else None,
                            socket_mode=socket_mode,
                            on_term=stop,
                            status=functools.partial(public, i + 1))
                if first:
                    entry["life"] = recorded_character(lay, bot)
                    entry["status"] = "playing"
                    print("life %d of %d: %s" % (i + 1, len(spec.seeds),
                                                 entry["life"]),
                          file=out, flush=True)
                first = False
                entry["episodes"] += 1
                _write_json(private / MANIFEST, manifest, 0o600)
                try:
                    s.serve()
                except Exception as e:
                    entry["status"] = "error: %s" % e
                    _write_json(private / MANIFEST, manifest, 0o600)
                    public(i + 1, "failed")
                    raise
                if not save_present(private / "save"):
                    break
                print("life %d saved; restoring it" % (i + 1), file=out,
                      flush=True)
            entry["status"] = "stopped" if stopping else "played"
            _write_json(private / MANIFEST, manifest, 0o600)
            if not stopping and i + 1 < len(spec.seeds):
                public(i + 1, "between")
                time.sleep(gap)
        manifest["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                             time.gmtime())
        manifest["stopped"] = stopping
        _write_json(private / MANIFEST, manifest, 0o600)
        if stopping:
            public(next((n + 1 for n, e in enumerate(manifest["lives"])
                         if e["status"] == "stopped"), len(spec.seeds)),
                   "stopped")
        else:
            public(len(spec.seeds), "over")
    finally:
        if main_thread:
            signal.signal(signal.SIGTERM, old)
    return 1 if stopping else 0


# ---- verification ------------------------------------------------------

@dataclass(slots=True)
class Verdict:
    ok: bool
    problems: list[str] = field(default_factory=list)
    played: int = 0
    unplayed: list[int] = field(default_factory=list)   # life indexes
    lives: list[Life] = field(default_factory=list)     # in manifest order


def verify(private: Path) -> Verdict:
    """Check a run's evaluation log against its manifest.

    A problem is anything that would make the run's score untrustworthy:
    a life that started from the wrong seed, cap or character, lives out of
    order, or a game in the log that the manifest does not name.  Lives the
    bot never reached are listed in ``unplayed``; they are not problems,
    and the run's score counts them as zero.
    """
    man = json.loads((private / MANIFEST).read_text())
    log = private / EVAL_LOG
    lives = read_log(log) if log.is_file() else []
    by_label = {lf.life: lf for lf in lives}
    v = Verdict(ok=True)
    cap = int(man["turn_cap"])
    expected_role = man.get("character", CHARACTER).get("role")
    named: set[str] = set()
    last_order = -1
    for entry in man["lives"]:
        label = entry.get("life")
        n = entry["index"] + 1
        if label is None:
            v.unplayed.append(entry["index"])
            continue
        named.add(label)
        lf = by_label.get(label)
        if lf is None:
            v.problems.append("life %d (%s) has no records in the log"
                              % (n, label))
            continue
        v.played += 1
        v.lives.append(lf)
        if lf.seed != entry["seed"]:
            v.problems.append("life %d started from another seed than the "
                              "manifest's" % n)
        if lf.turn_cap != cap:
            v.problems.append("life %d had turn cap %d, not %d"
                              % (n, lf.turn_cap, cap))
        if lf.role != expected_role:
            v.problems.append("life %d is a %s, not a %s"
                              % (n, lf.role, expected_role))
        if lf.turns > cap + 1:
            v.problems.append("life %d ran %d turns, past its cap"
                              % (n, lf.turns))
        if lf.order < last_order:
            v.problems.append("life %d started before the life listed "
                              "ahead of it" % n)
        last_order = lf.order
    for lf in lives:
        if lf.life not in named:
            v.problems.append("the log holds a life the manifest does not "
                              "name: %s" % lf.life)
    v.ok = not v.problems
    return v


def read_seeds_file(path: Path) -> tuple[int, ...]:
    """One seed per line; blank lines and ``#`` comments are skipped."""
    seeds: list[int] = []
    for line in path.read_text().splitlines():
        text = line.split("#", 1)[0].strip()
        if text:
            seeds.append(int(text))
    return tuple(seeds)


def run_score(v: Verdict, held: int | None = BENCH_HELD) -> float:
    """The run's headline: BALROG progress per life with held depth, the
    mean over every seed of the run, a life the bot never reached counting
    zero (so stopping early cannot raise the mean)."""
    total = len(v.lives) + len(v.unplayed)
    if total == 0:
        return 0.0
    return sum(balrog(lf, held=held) for lf in v.lives) / total
