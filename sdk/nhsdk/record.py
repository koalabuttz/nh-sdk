"""What actions did: the message log and the action outcome record.

These are raw-tier observations, not helpers.  They decide nothing; they keep
what the game showed so a script can tell an action that worked from one the
game refused without a word.

* :class:`MessageLog` keeps every message shown, each with its own sequence
  number.  Messages are not keyed by turn: many actions take no game time, so
  several of them share one turn.
* :class:`Outcome` compares the state before and after one action call (or a
  span of calls between :meth:`Game.mark` and :meth:`Game.since`).
* :func:`ending_lines` reads the windows the game shows as it ends (the
  tombstone, "Goodbye ...") into plain lines, so the log keeps what killed
  the hero.
"""

from __future__ import annotations

import re
from collections import deque
from dataclasses import dataclass
from typing import Iterator, Literal, Sequence, TypeAlias

from .wire import Need, Stats


#: Where a logged line came from.  ``game``: an ordinary message.  ``look``:
#: the answer to a free look (``;`` farlook, ``:`` look here), which takes no
#: game time.  ``prompt``: a line the game printed while it waited for a map
#: position, such as "Where do you want to travel to?" or "Pick a monster,
#: object or location."  ``ending``: the text the game showed as the episode
#: closed (see :attr:`Game.ending`).
Source: TypeAlias = Literal["game", "look", "prompt", "ending"]


@dataclass(frozen=True, slots=True)
class LogMessage:
    """One message the game showed.

    ``n`` is this message's sequence number in the log (0, 1, 2, ... in the
    order shown); use it as a cursor.  ``turn`` is the turn counter on screen
    when it appeared, kept as data: several messages, from several actions,
    can share a turn.  ``source`` says what kind of line it is (see
    :data:`Source`); free looks and position prompts are left out of
    ``since`` and ``last`` unless asked for.
    """

    n: int
    text: str
    turn: int | None
    source: Source = "game"

    @property
    def free(self) -> bool:
        """A free look's answer or a position prompt: not something that happened."""
        return self.source in ("look", "prompt")


class MessageLog:
    """Every message the game showed while this ``Game`` was attached.

    ``obs.messages`` holds only what is on screen at the latest prompt; this
    keeps the ones in between (the hits before a death, the reason an action
    was refused).  Read it with a cursor::

        cur = game.log.cursor
        game.keys("20s")
        for m in game.log.since(cur):
            print(m.n, m.turn, m.text)

    ``since`` and ``last`` leave out free lines: the answers of free looks
    (``look``, ``here``, a raw ``;`` or ``:``) and the prompts the game
    prints while it waits for a map position ("Where do you want to travel
    to?").  Pass ``free=True`` to get them too; iterating the log gives
    everything.  Only the newest ``keep`` messages are kept; sequence numbers
    keep counting.
    """

    def __init__(self, keep: int = 10000) -> None:
        self._items: deque[LogMessage] = deque(maxlen=keep)
        self._next = 0

    @property
    def cursor(self) -> int:
        """The sequence number the next message will get."""
        return self._next

    def since(self, cursor: int, free: bool = False) -> list[LogMessage]:
        """Messages with ``n >= cursor``, oldest first.

        Free looks and position prompts only with ``free=True``.
        """
        return [m for m in self._items
                if m.n >= cursor and (free or not m.free)]

    def last(self, count: int = 10, free: bool = False) -> list[LogMessage]:
        """The newest ``count`` messages, oldest first.

        Free looks and position prompts neither count nor appear unless
        ``free=True``.
        """
        if count <= 0:
            return []
        return [m for m in self._items if free or not m.free][-count:]

    def add(self, text: str, turn: int | None,
            source: Source = "game") -> LogMessage:
        m = LogMessage(self._next, text, turn, source)
        self._next += 1
        self._items.append(m)
        return m

    def __iter__(self) -> Iterator[LogMessage]:
        return iter(list(self._items))

    def __len__(self) -> int:
        return len(self._items)


@dataclass(frozen=True, slots=True)
class Mark:
    """A point to measure an :class:`Outcome` from (see ``Game.mark``)."""

    stats: Stats
    hero: tuple[int, int] | None
    log_cursor: int
    time_yes: int
    time_no: int
    actions: int


@dataclass(frozen=True, slots=True)
class Outcome:
    """What an action call, or a span of calls, did.

    It records evidence and decides nothing.  ``took_time`` is the game's own
    answer to "did that use game time" (True if any command in the span did,
    False if the game came back to the command prompt and none did, None if
    it never came back to the command prompt).  ``quiet`` is the silent
    no-op: no game time, no movement and no message.  A quiet outcome is a
    strong hint that the game refused the action, not a diagnosis; read
    ``messages`` and ``need`` for why.
    """

    before: Stats
    after: Stats
    hero_before: tuple[int, int] | None
    hero_after: tuple[int, int] | None
    took_time: bool | None
    messages: tuple[LogMessage, ...]
    need: Need | None
    actions: int
    closed: bool

    @property
    def moved(self) -> bool:
        """The hero is drawn somewhere else than before."""
        return (self.hero_before is not None and self.hero_after is not None
                and self.hero_before != self.hero_after)

    @property
    def turns(self) -> int | None:
        """How far the turn counter moved (None if it is not shown)."""
        if self.before.time is None or self.after.time is None:
            return None
        return self.after.time - self.before.time

    @property
    def hp_change(self) -> int | None:
        if self.before.hp is None or self.after.hp is None:
            return None
        return self.after.hp - self.before.hp

    @property
    def spent_time(self) -> bool:
        """The game says time passed (``took_time is True``), as a plain bool."""
        return self.took_time is True

    @property
    def quiet(self) -> bool:
        """Nothing observable happened: no time, no movement, no message."""
        return (self.took_time is not True and not self.turns
                and not self.moved and not self.messages and not self.closed)

    @property
    def text(self) -> str:
        """The messages, one per line."""
        return "\n".join(m.text for m in self.messages)

    def __str__(self) -> str:
        parts = ["took_time=%s" % self.took_time]
        if self.turns:
            parts.append("turns=%+d" % self.turns)
        if self.moved:
            parts.append("moved %s->%s" % (self.hero_before, self.hero_after))
        if self.hp_change:
            parts.append("hp %+d" % self.hp_change)
        if self.closed:
            parts.append("closed")
        else:
            parts.append("now %s" % (self.need.kind if self.need else None))
        if self.quiet:
            parts.append("QUIET")
        line = " ".join(parts)
        return line + "".join("\n  | " + m.text for m in self.messages)


class RunawayLoop(BaseException):
    """A run sent too many actions in a row without any game time passing.

    ``nhsdk run`` sets the bound (``--max-idle``, 500 by default).  Once
    raised, every later action raises it again, so a loop cannot spin on it.
    It derives from ``BaseException`` so ``except Exception`` does not swallow
    it.
    """


# ---------------------------------------------------------------- endings

_STONE_ROW = re.compile(r"^\s*\*?\|(.*)\|\s*\*?\s*$")
_GOLD = re.compile(r"^\d+ Au$")
_YEAR = re.compile(r"^\d{4}$")
_ART = re.compile(r"^[\s\-/\\|_*()]*$")


def _tombstone(lines: Sequence[str]) -> str | None:
    """The words on a tombstone, as one line: "Agent, 0 Au, killed by a jackal"."""
    inner = [m.group(1).strip() for m in map(_STONE_ROW.match, lines) if m]
    words = [w for w in inner if w and not _ART.match(w)
             and w not in ("REST", "IN", "PEACE")]
    if len(words) < 2 or not any(_GOLD.match(w) for w in words):
        return None
    name, rest = words[0], words[1:]
    gold = ""
    if rest and _GOLD.match(rest[0]):
        gold, rest = rest[0], rest[1:]
    cause: list[str] = []
    for w in rest:
        if _YEAR.match(w) or set(w) <= {"*", " "}:
            break
        cause.append(w)
    parts = [name] + ([gold] if gold else []) + [" ".join(cause)] if cause else []
    return "Tombstone: " + ", ".join(p for p in parts if p) if parts else None


_QUESTION = re.compile(r"\?\s*(\[[^\]]*\])?\s*(\(.*\))?\s*$")


def death_lines(messages: Sequence[str], keep: int = 8) -> list[str]:
    """The last command's messages, for an ending with no tombstone.

    Answering ``q`` or Escape to "Do you want your possessions identified?"
    ends the game without the tombstone, so the messages before it ("The
    jackal bites!", "You die...") are all that names the cause.  Questions
    are dropped; at most the last ``keep`` lines are kept.
    """
    out = [t for t in messages if t.strip() and not _QUESTION.search(t)]
    return out[-keep:]


def ending_lines(windows: Sequence[str]) -> list[str]:
    """Plain lines from the text windows the game showed as the episode ended.

    The tombstone becomes one line ("Tombstone: Agent, 0 Au, killed by
    falling down a mine shaft"); its drawing is dropped.  Other lines are
    kept as shown, with a line that ends in a comma joined to the next
    ("You died in ... with 50 points, and 0 pieces of gold, after 43
    moves.").
    """
    out: list[str] = []
    for text in windows:
        lines = text.split("\n")
        stone = _tombstone(lines)
        if stone is not None:
            out.append(stone)
        for line in lines:
            t = line.strip()
            if not t or _STONE_ROW.match(line) or _ART.match(t):
                continue
            if stone is not None and t.startswith("/") and t.endswith("\\"):
                continue                    # the stone's top: REST IN PEACE
            if out and out[-1].endswith(","):
                out[-1] += " " + t
            else:
                out.append(t)
    return out

