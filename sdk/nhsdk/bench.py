"""Score lives from the engine's evaluation log.

The engine records raw facts about each life (``win/agent/agent_eval.c``);
the launcher appends them, labelled by life, to an evaluation log
(``.nhsdk/eval/BOT.jsonl`` for a bot's session).  This module turns those
facts into the NH-Bench numbers.  Every formula lives here, so the score can
change without touching the engine or re-running a game:

- :func:`balrog`: BALROG progress for one life, the best of its deepest
  level and its peak experience level (plus the quest home levels, the
  Astral Plane and ascension), each valued by :mod:`nhsdk.progress`.  With
  ``held=N`` a level counts for depth only once the hero has lived ``N``
  more turns after first reaching it, within the life (and so within the
  turn cap).  The headline uses held depth with :data:`BENCH_HELD` turns,
  because the dive test showed plain depth rewards stair-diving; plain
  BALROG is still reported beside it.
- :func:`rungs`: the milestone ladder, the rungs a life reached.
- :func:`death_class`: why a life ended, in the classes of the design's
  cause-of-death report.
- :func:`summarize`: means with bootstrap intervals, and the score by life
  position within a session (the learning chart).

``nhsdk score`` prints these for a bot or a log file.
"""

from __future__ import annotations

import json
import random
import statistics
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .progress import ASCENSION, value

#: The benchmark's per-life turn cap (David, 2026-12-06: "a start", to be
#: adjusted if needed).  Benchmark runs pass it to the launcher as
#: ``--turn-cap``; ordinary play sessions have no cap unless asked.
BENCH_TURN_CAP = 5000

#: The headline's hold: a level counts for depth only once the hero is still
#: alive this many turns after first reaching it (David, 2026-12-06, after
#: the dive test).  Fitted to batch 3 and 4 data; still to be checked on
#: fresh seeds.  ``held=None`` anywhere below means plain BALROG depth.
BENCH_HELD = 500

#: The reference folder an agent may read in the benchmark's main
#: ("reference on") arm, relative to the checkout.  The second number comes
#: from the same bots without any of it (David, 2026-12-06).
REFERENCE_PATHS = ("wiki", "learnings")


def reference_paths() -> tuple[str, ...]:
    """The folders that make up the reference: present in the main arm,
    removed (with the guide's ``<!-- wiki:start/end -->`` block) in the
    reference-off arm.  The game's own source tree (``src/``, ``include/``,
    ``dat/``, ``doc/``) holds everything the wiki does, so neither arm
    should ship it."""
    return REFERENCE_PATHS


#: The ladder proposed in the design (all rungs weighted one).  "oracle" is
#: reaching the Oracle's centre room or paying her; the rest are engine
#: achievements: rank titles at XL 6 and XL 10, Minetown, Sokoban, its
#: prize, the Mines' End luckstone, killing Medusa.
DEFAULT_RUNGS: tuple[str, ...] = (
    "rank2", "rank3", "minetown", "oracle", "sokoban", "soko_prize",
    "mines_prize", "medusa",
)

QUEST = "The Quest"

#: How a life ended, as the engine names it, for lives that did not die.
NOT_DEATHS = frozenset({"cap", "quit", "escaped", "ascended"})


@dataclass(frozen=True, slots=True)
class Level:
    """The first arrival on one level."""
    dnum: int
    dlevel: int
    dungeon: str
    depth: int
    special: str | None
    turn: int


@dataclass(frozen=True, slots=True)
class End:
    """The engine's record of how a life ended."""
    how: str                 # "died", "starved", "quit", "cap", ...
    turn: int
    killer: str | None
    helpless: str | None     # what the hero was helpless from, if anything
    repeat: int              # a counted command still running
    occupation: str | None   # "searching", "eating", ... still running
    dungeon: str | None
    depth: int
    hunger: str | None
    raw: Mapping[str, Any]


@dataclass(slots=True)
class Life:
    """Everything the log says about one life."""
    life: str
    order: int                         # position of its first line in the log
    source: str = ""                   # the log it came from (a session)
    seed: int | None = None
    turn_cap: int = 0
    role: str | None = None
    levels: list[Level] = field(default_factory=list)
    xl: list[tuple[int, int]] = field(default_factory=list)   # (xl, turn)
    achievements: dict[str, int] = field(default_factory=dict)  # name: turn
    oracle_turn: int | None = None
    snapshot_depth: int = 0            # from restore/saving records
    snapshot_xl: int = 1
    end: End | None = None
    saved: bool = False
    last_turn: int = 0
    restores: int = 0

    @property
    def status(self) -> str:
        """``died`` (any death), ``cap``, ``quit``, ``escaped``,
        ``ascended``, ``saved`` (may continue) or ``unfinished`` (the
        episode stopped with no record of why: abandoned or crashed)."""
        if self.end is not None:
            return self.end.how if self.end.how in NOT_DEATHS else "died"
        return "saved" if self.saved else "unfinished"

    @property
    def turns(self) -> int:
        return self.end.turn if self.end is not None else self.last_turn


# ---- reading ---------------------------------------------------------------

def read_lines(lines: Iterable[str], source: str = "") -> list[Life]:
    """Group evaluation records into lives, in the order they started.

    Lines carry the life label the launcher stamped on them; unlabelled
    lines (a launch without ``--life``) start a new life at each ``start``.
    Unparsable lines are skipped.
    """
    lives: dict[str, Life] = {}
    anon = 0
    current_anon: str | None = None
    for n, line in enumerate(lines):
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if not isinstance(rec, dict) or "ev" not in rec:
            continue
        label = rec.get("life")
        if not isinstance(label, str):
            if rec["ev"] == "start" or current_anon is None:
                anon += 1
                current_anon = "%s#%d" % (source or "unlabelled", anon)
            label = current_anon
        life = lives.get(label)
        if life is None:
            life = lives[label] = Life(life=label, order=n, source=source)
        _apply(life, rec)
    return sorted(lives.values(), key=lambda lf: lf.order)


def read_log(path: Path) -> list[Life]:
    with open(path, encoding="utf-8", errors="replace") as f:
        return read_lines(f, source=path.stem)


def _int(rec: Mapping[str, Any], key: str, default: int = 0) -> int:
    v = rec.get(key)
    return v if isinstance(v, int) and not isinstance(v, bool) else default


def _str(rec: Mapping[str, Any], key: str) -> str | None:
    v = rec.get(key)
    return v if isinstance(v, str) else None


def _apply(life: Life, rec: Mapping[str, Any]) -> None:
    ev = rec["ev"]
    turn = _int(rec, "turn")
    life.last_turn = max(life.last_turn, turn)
    if ev in ("start", "restore"):
        seed = rec.get("seed")
        life.seed = seed if isinstance(seed, int) else life.seed
        life.turn_cap = _int(rec, "turn_cap", life.turn_cap)
        life.role = _str(rec, "role") or life.role
        if ev == "restore":
            life.restores += 1
            life.saved = False
    if ev in ("restore", "saving"):
        life.snapshot_depth = max(life.snapshot_depth, _int(rec, "maxdepth"))
        life.snapshot_xl = max(life.snapshot_xl, _int(rec, "maxxl", 1))
    if ev == "restore":
        for name in rec.get("achievements") or []:
            if isinstance(name, str):
                life.achievements.setdefault(name, turn)
    elif ev == "level":
        key = (_int(rec, "dnum"), _int(rec, "dlevel"))
        if all((lv.dnum, lv.dlevel) != key for lv in life.levels):
            life.levels.append(Level(key[0], key[1], _str(rec, "dungeon") or "",
                                     _int(rec, "depth"), _str(rec, "special"),
                                     turn))
    elif ev == "xl" or (ev == "start" and "xl" in rec):
        life.xl.append((_int(rec, "xl", 1), turn))
    elif ev == "ach":
        name = _str(rec, "name")
        if name:
            life.achievements.setdefault(name, turn)
    elif ev == "oracle":
        if life.oracle_turn is None:
            life.oracle_turn = turn
    elif ev == "saved":
        life.saved = True
    elif ev == "end":
        life.end = End(how=_str(rec, "how") or "unknown", turn=turn,
                       killer=_str(rec, "killer"),
                       helpless=_str(rec, "helpless"),
                       repeat=_int(rec, "repeat"),
                       occupation=_str(rec, "occupation"),
                       dungeon=_str(rec, "dungeon"), depth=_int(rec, "depth"),
                       hunger=_str(rec, "hunger"), raw=dict(rec))
        for name in rec.get("achievements") or []:
            if isinstance(name, str):
                life.achievements.setdefault(name, turn)


# ---- per-life measures -------------------------------------------------------

def _until(turn: int | None, at: int | None) -> bool:
    return at is None or (turn is not None and turn <= at)


def max_depth(life: Life, *, at: int | None = None,
              held: int | None = None) -> int:
    """The deepest level reached (by turn ``at``, if given).

    With ``held``, a level counts only if the life went on for ``held``
    more turns after first reaching it.
    """
    end = life.turns if at is None else min(at, life.turns)
    best = 1
    for lv in life.levels:
        if lv.depth <= 0 or not _until(lv.turn, at):
            continue
        if held is not None and lv.turn + held > end:
            continue
        best = max(best, lv.depth)
    if held is None and at is None:
        best = max(best, life.snapshot_depth)
        if life.end is not None:
            best = max(best, _int(life.end.raw, "maxdepth"))
    return best


def max_xl(life: Life, *, at: int | None = None) -> int:
    """The highest experience level the life had (by turn ``at``)."""
    best = max([x for x, t in life.xl if _until(t, at)], default=1)
    if at is None:
        best = max(best, life.snapshot_xl)
        if life.end is not None:
            best = max(best, _int(life.end.raw, "maxxl", 1))
    return best


def reached(life: Life, milestone: str, *, at: int | None = None) -> bool:
    """Whether the life reached a ladder milestone (by turn ``at``)."""
    turns = [life.achievements.get(milestone)]
    if milestone == "oracle":      # reaching her counts, not only paying
        turns.append(life.oracle_turn)
    return any(t is not None and _until(t, at) for t in turns)


def milestones(life: Life, *, at: int | None = None,
               held: int | None = None) -> list[str]:
    """Every BALROG milestone the life reached, as table keys."""
    out = ["Dlvl:%d" % max_depth(life, at=at, held=held),
           "Xp:%d" % max_xl(life, at=at)]
    for lv in life.levels:
        if lv.dungeon == QUEST and 1 <= lv.dlevel <= 5 and _until(lv.turn, at):
            out.append("Home %d" % lv.dlevel)
    if reached(life, "astral", at=at):
        out.append("Astral Plane")
    if reached(life, "ascended", at=at):
        out.append(ASCENSION)
    return out


def balrog(life: Life, *, at: int | None = None,
           held: int | None = None) -> float:
    """BALROG progress: the best value among the milestones reached."""
    return max(value(m) for m in milestones(life, at=at, held=held))


def rungs(life: Life, ladder: Sequence[str] = DEFAULT_RUNGS, *,
          at: int | None = None) -> list[str]:
    """The ladder rungs the life reached, in ladder order."""
    return [r for r in ladder if reached(life, r, at=at)]


def death_class(life: Life) -> str | None:
    """Why a life ended, for the cause-of-death report; None if it did not.

    ``helpless_hunger`` (starved or fainted), ``helpless_frozen`` (killed
    while paralysed, asleep or otherwise helpless), ``busy`` (killed while a
    counted command or an occupation such as searching ran), ``fight``
    (killed by a monster), ``other`` (poison, traps, drowning, ...).
    """
    end = life.end
    if end is None or end.how in NOT_DEATHS:
        return None
    killer = (end.killer or "").lower()
    helpless = (end.helpless or "").lower()
    if end.how == "starved" or "faint" in killer or "faint" in helpless \
            or "starv" in killer:
        return "helpless_hunger"
    if end.helpless:
        return "helpless_frozen"
    if end.repeat > 0 or end.occupation:
        return "busy"
    if end.how == "died" and killer.startswith("killed by"):
        return "fight"
    return "other"


# ---- across lives ------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class Mean:
    mean: float
    low: float
    high: float
    n: int

    def __str__(self) -> str:
        return "%.4f [%.4f, %.4f] (n=%d)" % (self.mean, self.low, self.high,
                                              self.n)


def bootstrap(values: Sequence[float], *, reps: int = 2000,
              seed: int = 1) -> Mean:
    """The mean with a 95% percentile bootstrap interval."""
    if not values:
        return Mean(0.0, 0.0, 0.0, 0)
    rng = random.Random(seed)
    k = len(values)
    means = sorted(statistics.fmean(rng.choices(values, k=k))
                   for _ in range(reps))
    return Mean(statistics.fmean(values), means[int(0.025 * reps)],
                means[min(reps - 1, int(0.975 * reps))], k)


def life_row(life: Life, *, ladder: Sequence[str] = DEFAULT_RUNGS,
             at: int | None = None, held: int | None = BENCH_HELD
             ) -> dict[str, Any]:
    """One life as a flat record, for tables and JSON.

    ``balrog`` is the headline (held depth unless ``held`` is None);
    ``balrog_plain`` and ``max_depth`` use every level reached.
    """
    end = life.end
    return {
        "life": life.life, "source": life.source, "seed": life.seed,
        "role": life.role, "status": life.status, "turns": life.turns,
        "turn_cap": life.turn_cap,
        "max_depth": max_depth(life, at=at),
        "held_depth": max_depth(life, at=at, held=held),
        "max_xl": max_xl(life, at=at),
        "balrog": balrog(life, at=at, held=held),
        "balrog_plain": balrog(life, at=at),
        "held": held,
        "rungs": rungs(life, ladder, at=at),
        "achievements": sorted(life.achievements),
        "oracle_turn": life.oracle_turn,
        "death_class": death_class(life),
        "how": end.how if end else None,
        "killer": end.killer if end else None,
        "helpless": end.helpless if end else None,
        "died_in": end.dungeon if end else None,
        "died_depth": end.depth if end else None,
    }


def summarize(lives: Sequence[Life], *, ladder: Sequence[str] = DEFAULT_RUNGS,
              at: int | None = None, held: int | None = BENCH_HELD
              ) -> dict[str, Any]:
    """Scored numbers and the two reports for a set of lives.

    Lives whose episode is still saved (not over) are left out of the
    scored means and counted separately.  Position within a session is the
    order of lives within each source log.
    """
    done = [lf for lf in lives if lf.status != "saved"]
    rows = [life_row(lf, ladder=ladder, at=at, held=held) for lf in done]
    by_pos: dict[int, list[float]] = {}
    seen: dict[str, int] = {}
    for lf, row in zip(done, rows):
        pos = seen.get(lf.source, 0) + 1
        seen[lf.source] = pos
        by_pos.setdefault(pos, []).append(row["balrog"])
    causes: dict[str, int] = {}
    for row in rows:
        c = row["death_class"] or row["status"]
        causes[c] = causes.get(c, 0) + 1
    deaths = [r for r in rows if r["death_class"]]
    helpless = [r for r in deaths
                if r["death_class"] in ("helpless_hunger", "helpless_frozen")]
    return {
        "lives": len(done),
        "still_saved": len(lives) - len(done),
        # lives played under another cap than the benchmark's are not
        # comparable with a benchmark run; this shows any mix
        "turn_caps": sorted({lf.turn_cap for lf in done}),
        "held": held,
        "balrog": bootstrap([r["balrog"] for r in rows]),
        "balrog_plain": bootstrap([r["balrog_plain"] for r in rows]),
        "rungs": bootstrap([float(len(r["rungs"])) for r in rows]),
        "max_depth": bootstrap([float(r["max_depth"]) for r in rows]),
        "any_rung": sum(1 for r in rows if r["rungs"]) / len(rows)
        if rows else 0.0,
        "by_position": {p: statistics.fmean(v) for p, v in sorted(by_pos.items())},
        "by_position_n": {p: len(v) for p, v in sorted(by_pos.items())},
        "causes": dict(sorted(causes.items())),
        "helpless_share": len(helpless) / len(deaths) if deaths else 0.0,
        "rows": rows,
    }
