"""Typed records for the v1 agent wire (doc/agent-interface.md).

Everything the game publishes arrives as one of these records.  Parsing is
strict about the shapes NH-SDK relies on and keeps the original JSON on each
record (``raw``) so a script can always drop down to the exact wire value.
"""

from __future__ import annotations

import enum
import json
from dataclasses import dataclass, field
from typing import (
    TYPE_CHECKING, Any, Final, Iterable, Iterator, Literal, Mapping, Sequence,
    TypeAlias, Union, cast, overload,
)

if TYPE_CHECKING:
    from .shop import ShopInfo

MAP_W: Final = 80
MAP_H: Final = 21

JSON: TypeAlias = dict[str, Any]

Color: TypeAlias = Literal[
    "black", "red", "green", "brown", "blue", "magenta", "cyan", "gray",
    "none", "orange", "brightgreen", "yellow", "brightblue", "brightmagenta",
    "brightcyan", "white",
]

# Public style bits (doc/agent-interface.md section 2.1).
BOLD: Final = 1
DIM: Final = 2
ITALIC: Final = 4
UNDERLINE: Final = 8
BLINK: Final = 16
INVERSE: Final = 32


class Fact(enum.IntFlag):
    """Display facts the game computes for a map cell (section 2.4 of the wire).

    These are what the display layer already knows for every player, published
    as data instead of only as the inverse highlight: the hero, a pet, a
    statue (drawn with a monster letter), a pile of more than one object
    stack, a monster shown by detection rather than sight, and a door or
    doorway (an open door is drawn ``|`` or ``-`` like a wall, a doorway
    ``.`` like floor, so only this fact tells them apart).  Whether a
    monster is peaceful is not a display fact; farlook (``;``) says so.
    """

    HERO = 1
    PET = 2
    STATUE = 4
    PILE = 8
    DETECTED = 16
    DOOR = 32


class WireError(Exception):
    """The game sent something this client must reject."""


@dataclass(frozen=True, slots=True)
class Cell:
    """One displayed map square: what a human player sees there."""

    char: str
    color: Color
    style: int
    frame: Color

    @property
    def inverse(self) -> bool:
        return bool(self.style & INVERSE)


BLANK: Final = Cell(" ", "none", 0, "none")


@dataclass(frozen=True, slots=True)
class StatusValue:
    text: str
    color: Color
    style: int


class Conditions:
    """The status conditions shown ("Blind", "Stun", "Conf", ...).

    Behaves like a tuple of :class:`StatusValue` (index, iterate, ``len``,
    compare equal to a tuple), but ``in`` also takes the condition's name,
    compared without regard to case, so ``"Blind" in obs.conditions`` works
    and type-checks.  ``names`` lists the texts.
    """

    __slots__ = ("_items",)

    def __init__(self, items: Iterable[StatusValue] = ()) -> None:
        self._items: tuple[StatusValue, ...] = tuple(items)

    @property
    def names(self) -> tuple[str, ...]:
        return tuple(c.text for c in self._items)

    def has(self, name: str) -> bool:
        """Whether a condition named ``name`` is shown (case-insensitive)."""
        want = name.strip().lower()
        return any(c.text.strip().lower() == want for c in self._items)

    def __contains__(self, item: object) -> bool:
        if isinstance(item, str):
            return self.has(item)
        return item in self._items

    def __iter__(self) -> Iterator[StatusValue]:
        return iter(self._items)

    def __len__(self) -> int:
        return len(self._items)

    @overload
    def __getitem__(self, i: int) -> StatusValue: ...
    @overload
    def __getitem__(self, i: slice) -> tuple[StatusValue, ...]: ...
    def __getitem__(self, i: int | slice) -> StatusValue | tuple[StatusValue, ...]:
        return self._items[i]

    def __eq__(self, other: object) -> bool:
        if isinstance(other, Conditions):
            return self._items == other._items
        return self._items == other

    def __hash__(self) -> int:
        return hash(self._items)

    def __repr__(self) -> str:
        return "Conditions(%r)" % (self._items,)


@dataclass(frozen=True, slots=True)
class Message:
    """One message-window line. ``e`` is the event counter, unique per episode."""

    e: int
    text: str
    style: int


@dataclass(frozen=True, slots=True)
class Window:
    """A menu or text window currently on screen."""

    w: str
    kind: Literal["menu", "text"]
    title: str
    content: str
    pages: int
    mode: Literal["none", "one", "any"] | None = None


# ---------------------------------------------------------------- requests


@dataclass(frozen=True, slots=True)
class KeyNeed:
    """The game wants one key: a command, a single key, or a direction.

    At the command prompt ``took_time`` says whether the previous command
    took game time, from the game's own flag: False for a refused move, a
    bump into a wall or a free action such as ``i``.  It is None before the
    first command and on other key requests.  Prefer it to the turn counter:
    a Fast hero sometimes acts without the counter moving.
    """

    id: int
    kind: Literal["command", "key", "direction"]
    prompt: str | None = None
    took_time: bool | None = None


@dataclass(frozen=True, slots=True)
class PositionNeed:
    """The game wants a map position (travel, farlook, targeting)."""

    id: int
    prompt: str
    x0: int
    y0: int
    x1: int
    y1: int
    kind: Literal["position"] = "position"


def offered_letters(prompt: str) -> str | None:
    """The item letters an item prompt offers, from its ``[...]`` suffix.

    ``"What do you want to eat? [de or ?*]"`` gives ``"de"``, and ``"[a-c or
    ?*]"`` gives ``"abc"``.  ``-`` (bare hands, for example) and ``$`` are
    kept; the ``?`` and ``*`` list keys are not.  None when the prompt shows
    no item list (an item list always offers ``*``, so ``"[ynq]"`` is not
    one).
    """
    end = prompt.rfind("]")
    start = prompt.rfind("[", 0, end)
    if start < 0 or end < 0:
        return None
    inner = prompt[start + 1:end]
    if "*" not in inner:
        return None  # "[ynq]" is a question's answer list, not an item list
    head = inner.split(" or ", 1)[0] if " or " in inner else inner
    if head.strip() in ("?*", "*", "?"):
        return ""
    out: list[str] = []
    for token in head.split():
        i = 0
        while i < len(token):
            c = token[i]
            if (i + 2 < len(token) and token[i + 1] == "-"
                    and c.isalpha() and token[i + 2].isalpha()):
                out.extend(chr(b) for b in range(ord(c), ord(token[i + 2]) + 1))
                i += 3
                continue
            if c.isalnum() or c in "-$#":
                out.append(c)
            elif c not in "?*":
                return None
            i += 1
    return "".join(dict.fromkeys(out))


@dataclass(frozen=True, slots=True)
class YnNeed:
    """A yes/no style question. ``choices`` is None when any key is allowed.

    Item prompts ("What do you want to eat? [de or ?*]") have ``choices``
    None; ``letters`` reads the offered item letters from the prompt.
    """

    id: int
    prompt: str
    choices: str | None
    default: int | None
    numeric: bool
    kind: Literal["yn"] = "yn"

    @property
    def letters(self) -> str | None:
        """The item letters offered in the prompt's ``[...]``, if it has one."""
        if self.choices is not None:
            return None
        return offered_letters(self.prompt)


@dataclass(frozen=True, slots=True)
class LineNeed:
    """A line of text (``line``) or an extended command name (``extcmd``)."""

    id: int
    kind: Literal["line", "extcmd"]
    prompt: str
    max: int


@dataclass(frozen=True, slots=True)
class MenuNeed:
    """A menu to answer. Fetch its rows first; see ``Game.menu_rows``."""

    id: int
    menu: str
    mode: Literal["none", "one", "any"]
    content: str
    pages: int
    kind: Literal["menu"] = "menu"


@dataclass(frozen=True, slots=True)
class AckNeed:
    """A blocking text display to read and acknowledge."""

    id: int
    content: str
    pages: int
    kind: Literal["ack"] = "ack"


Need: TypeAlias = Union[KeyNeed, PositionNeed, YnNeed, LineNeed, MenuNeed, AckNeed]


# ---------------------------------------------------------------- page rows


@dataclass(frozen=True, slots=True)
class MenuRow:
    """A menu entry. ``r`` is the public row id used to select it."""

    r: int
    text: str
    selectable: bool
    key: int | None
    group: int | None
    initial: int | None
    style: int
    color: Color
    icon: Cell | None

    @property
    def letter(self) -> str | None:
        """The item letter shown before the row (``key`` as text), if any."""
        return chr(self.key) if self.key is not None else None


@dataclass(frozen=True, slots=True)
class TextRow:
    """A plain text line in a menu or text window."""

    text: str
    style: int


Row: TypeAlias = Union[MenuRow, TextRow]


# ---------------------------------------------------------------- status

Hunger: TypeAlias = Literal["Satiated", "Hungry", "Weak", "Fainting",
                            "Fainted", "Starved"]
Encumbrance: TypeAlias = Literal["Burdened", "Stressed", "Strained",
                                 "Overtaxed", "Overloaded"]

_HUNGER: Final[frozenset[str]] = frozenset(
    ("Satiated", "Hungry", "Weak", "Fainting", "Fainted", "Starved"))
_ENCUMBRANCE: Final[frozenset[str]] = frozenset(
    ("Burdened", "Stressed", "Strained", "Overtaxed", "Overloaded"))


def _int(text: str | None) -> int | None:
    if text is None:
        return None
    try:
        return int(text)
    except ValueError:
        return None


@dataclass(frozen=True, slots=True)
class Stats:
    """Typed values read from the displayed status lines.

    A field is None when the status lines do not show it: ``xl`` while
    polymorphed (``hd`` is shown instead), ``depth`` on a level the game names
    instead of numbering (``level`` then holds the name, such as
    ``"Home 1"`` or ``"Fort Ludios"``), ``hunger`` when not hungry and
    ``encumbrance`` when unencumbered.  ``strength`` stays text because the
    game shows values such as ``"18/50"`` and ``"18/**"``.
    """

    hp: int | None
    hp_max: int | None
    pw: int | None
    pw_max: int | None
    ac: int | None
    xl: int | None
    hd: int | None
    time: int | None
    gold: int | None
    depth: int | None
    level: str | None
    hunger: Hunger | None
    encumbrance: Encumbrance | None
    strength: str | None
    dexterity: int | None
    constitution: int | None
    intelligence: int | None
    wisdom: int | None
    charisma: int | None
    alignment: str | None
    title: str | None

    @classmethod
    def parse(cls, status: Mapping[str, StatusValue]) -> Stats:
        def t(name: str) -> str | None:
            v = status.get(name)
            return v.text.strip() if v is not None else None

        level = t("dungeon-level")
        depth = None
        if level is not None and level.startswith("Dlvl:"):
            depth = _int(level[5:])
        gold = t("gold")
        if gold is not None and ":" in gold:
            gold = gold.split(":", 1)[1]
        hunger = t("hunger")
        enc = t("carrying-capacity")
        return cls(
            hp=_int(t("hitpoints")), hp_max=_int(t("hitpoints-max")),
            pw=_int(t("power")), pw_max=_int(t("power-max")),
            ac=_int(t("armor-class")), xl=_int(t("experience-level")),
            hd=_int(t("HD")), time=_int(t("time")), gold=_int(gold),
            depth=depth, level=level,
            hunger=cast(Hunger, hunger) if hunger in _HUNGER else None,
            encumbrance=cast(Encumbrance, enc) if enc in _ENCUMBRANCE else None,
            strength=t("strength"), dexterity=_int(t("dexterity")),
            constitution=_int(t("constitution")),
            intelligence=_int(t("intelligence")), wisdom=_int(t("wisdom")),
            charisma=_int(t("charisma")), alignment=t("alignment"),
            title=t("title"),
        )


# ---------------------------------------------------------------- records


@dataclass(frozen=True, slots=True)
class Hello:
    profile: str
    policy: str
    raw: JSON = field(repr=False, compare=False)


@dataclass(frozen=True, slots=True)
class Obs:
    """A full snapshot of what the player sees at a decision boundary."""

    seq: int
    cells: tuple[tuple[Cell, ...], ...]
    facts: Mapping[tuple[int, int], Fact]
    under: Mapping[tuple[int, int], Cell]
    cursor: tuple[int, int] | None
    status: Mapping[str, StatusValue]
    conditions: Conditions
    messages: tuple[Message, ...]
    history: tuple[Message, ...]
    windows: tuple[Window, ...]
    need: Need | None
    raw: JSON = field(repr=False, compare=False)
    #: The shop the hero entered and has not left, as the entry message and
    #: ``Iu`` show it (see ``nhsdk.shop``).  Set by ``Game``, never by the wire.
    shop: ShopInfo | None = None

    def has_condition(self, name: str) -> bool:
        """Whether the status line shows the condition ``name`` ("Blind")."""
        return self.conditions.has(name)

    def cell(self, x: int, y: int) -> Cell:
        """The cell at ``(x, y)``: ``x`` in 0..79, ``y`` in 0..20.

        Raises IndexError naming the coordinates when either is outside
        the map, negative ones included (a bare list index would wrap them
        to the far edge).
        """
        if not (0 <= x < MAP_W and 0 <= y < MAP_H):
            raise IndexError("cell (%d, %d) is off the map: x is 0..%d, y is 0..%d"
                             % (x, y, MAP_W - 1, MAP_H - 1))
        return self.cells[y][x]

    def rows(self) -> list[str]:
        """The map as 21 strings of 80 characters, indexed ``[y][x]``."""
        return ["".join(c.char for c in row) for row in self.cells]

    def find(self, char: str, terrain: bool = False) -> list[tuple[int, int]]:
        """Every ``(x, y)`` showing ``char``.

        The map shows the top thing on a square, so a ``>`` under the hero,
        a monster or an object is not found.  With ``terrain=True`` those
        squares are matched on what the hero remembers under them instead
        (see :meth:`terrain`): ``obs.find(">", terrain=True)`` finds the
        down stairs the hero stands on.
        """
        return [(x, y) for y, row in enumerate(self.cells)
                for x, c in enumerate(row)
                if (self.under.get((x, y), c) if terrain else c).char == char]

    def terrain(self, x: int, y: int) -> Cell:
        """What the hero remembers at ``(x, y)`` under any monster or object.

        Where the map shows the hero, a monster or an object, this is the
        terrain under it (or a trap the hero has seen), as the game's own
        ``#terrain`` command shows it: ``>`` for stairs under the hero, ``.``
        for floor under a dagger.  Elsewhere, and where the hero remembers
        nothing under it, it is the displayed cell.  Not published while
        hallucinating, stunned, confused, engulfed or underwater (``#terrain``
        refuses then too); ``here()`` still works.
        """
        cell = self.cell(x, y)
        return self.under.get((x, y), cell)

    @property
    def under_hero(self) -> str | None:
        """The character of the remembered terrain under the hero, or None.

        ``">"`` when the hero stands on the down stairs, ``"<"`` on the up
        stairs, ``"{"`` on a fountain; ``"."`` on plain floor.  None when the
        hero is not drawn or nothing is published (see :meth:`terrain`).
        """
        at = self.where(Fact.HERO)
        if not at:
            return None
        c = self.under.get(at[0])
        return c.char if c is not None else None

    def fact(self, x: int, y: int) -> Fact:
        """The display facts of one cell (``Fact(0)`` when it has none)."""
        return self.facts.get((x, y), Fact(0))

    def where(self, fact: Fact) -> list[tuple[int, int]]:
        """Every ``(x, y)`` carrying ``fact``: ``obs.where(Fact.PET)``."""
        return [xy for xy, f in sorted(self.facts.items(),
                                       key=lambda kv: (kv[0][1], kv[0][0]))
                if f & fact]

    @property
    def hero(self) -> tuple[int, int] | None:
        """Where the hero is, as the player sees it.

        The cell drawn as the hero, or, when no cell is (inside a vapor
        cloud, whose glyph covers the hero's square), the cursor while the
        game waits for a command or a direction: the game puts the cursor
        on the hero then, as a player sees on screen.  None at other
        requests when the hero is not drawn.
        """
        at = self.where(Fact.HERO)
        if at:
            return at[0]
        need = self.need
        if (isinstance(need, KeyNeed) and need.kind in ("command", "direction")
                and self.cursor is not None):
            return self.cursor
        return None

    def status_text(self, name: str) -> str | None:
        v = self.status.get(name)
        return v.text if v is not None else None

    @property
    def stats(self) -> Stats:
        """The status lines as typed values (``obs.stats.hp``, ``.hunger``)."""
        return Stats.parse(self.status)

    def window(self, content: str) -> Window | None:
        for w in self.windows:
            if w.content == content:
                return w
        return None


@dataclass(frozen=True, slots=True)
class Page:
    content: str
    page: int
    pages: int
    rows: tuple[Row, ...]


@dataclass(frozen=True, slots=True)
class Invalid:
    code: Literal["schema", "stale", "kind", "range", "incomplete"]


@dataclass(frozen=True, slots=True)
class Closed:
    pass


Record: TypeAlias = Union[Hello, Obs, Page, Invalid, Closed]


# ---------------------------------------------------------------- parsing


def _cell(v: Sequence[Any]) -> Cell:
    return Cell(str(v[0]), cast(Color, v[1]), int(v[2]), cast(Color, v[3]))


def _status(v: Mapping[str, Any]) -> StatusValue:
    return StatusValue(str(v["text"]), cast(Color, v["color"]), int(v["style"]))


def _msg(v: Mapping[str, Any]) -> Message:
    return Message(int(v["e"]), str(v["text"]), int(v["style"]))


def parse_need(v: Mapping[str, Any] | None) -> Need | None:
    if v is None:
        return None
    kind = v["kind"]
    i = int(v["id"])
    if kind in ("command", "key", "direction"):
        took = v.get("took_time")
        return KeyNeed(i, kind, v.get("prompt"),
                       bool(took) if took is not None else None)
    if kind == "position":
        return PositionNeed(i, v["prompt"], v["x0"], v["y0"], v["x1"], v["y1"])
    if kind == "yn":
        return YnNeed(i, v["prompt"], v["choices"], v["default"], v["numeric"])
    if kind in ("line", "extcmd"):
        return LineNeed(i, kind, v["prompt"], v["max"])
    if kind == "menu":
        return MenuNeed(i, v["menu"], v["mode"], v["content"], v["pages"])
    if kind == "ack":
        return AckNeed(i, v["content"], v["pages"])
    raise WireError("unknown need kind %r" % (kind,))


def parse_row(v: Mapping[str, Any]) -> Row:
    if "r" in v:
        icon = v.get("icon")
        return MenuRow(int(v["r"]), str(v["text"]), bool(v["selectable"]),
                       v["key"], v["group"], v["initial"], int(v["style"]),
                       cast(Color, v["color"]),
                       _cell(icon) if icon is not None else None)
    return TextRow(str(v["text"]), int(v["style"]))


def parse_obs(rec: JSON) -> Obs:
    if rec.get("base") is not None:
        raise WireError("delta snapshots are not negotiated by llm-final-v1")
    pal: dict[int, Cell] = {0: BLANK}
    for entry in rec["pal"]:
        pal[int(entry[0])] = _cell(entry[1:5])
    grid = [[BLANK] * MAP_W for _ in range(MAP_H)]
    for x, y, pid in rec["map"]:
        if pid not in pal:
            raise WireError("map names undefined palette id %r" % (pid,))
        if not (0 <= x < MAP_W and 0 <= y < MAP_H):
            raise WireError("map coordinate out of range: %r" % ((x, y),))
        grid[y][x] = pal[pid]
    facts: dict[tuple[int, int], Fact] = {}
    for x, y, bits in rec.get("flags", ()):
        facts[(int(x), int(y))] = Fact(int(bits))
    under: dict[tuple[int, int], Cell] = {}
    for x, y, pid in rec.get("under", ()):
        if pid not in pal or pid == 0:
            raise WireError("under names undefined palette id %r" % (pid,))
        under[(int(x), int(y))] = pal[pid]
    cur = rec.get("cur")
    return Obs(
        seq=int(rec["seq"]),
        cells=tuple(tuple(row) for row in grid),
        facts=facts,
        under=under,
        cursor=(int(cur[0]), int(cur[1])) if cur else None,
        status={k: _status(v) for k, v in rec["s"].items() if v is not None},
        conditions=Conditions(_status(c) for c in rec["cond"]),
        messages=tuple(_msg(m) for m in rec["msg"]),
        history=tuple(_msg(m) for m in rec["hist"]),
        windows=tuple(
            Window(w["w"], w["kind"], w["title"], w["content"], w["pages"],
                   w.get("mode"))
            for w in rec["windows"]),
        need=parse_need(rec["need"]),
        raw=rec,
    )


def parse_record(rec: JSON) -> Record | None:
    """Turn one logical (already assembled) record into a typed value.

    Returns None for transport-only records the caller does not need.
    """
    t = rec.get("type")
    if t == "hello":
        return Hello(str(rec["profile"]), str(rec["policy"]), rec)
    if t == "obs":
        return parse_obs(rec)
    if t == "page":
        return Page(str(rec["content"]), int(rec["page"]), int(rec["pages"]),
                    tuple(parse_row(r) for r in rec["rows"]))
    if t == "invalid":
        return Invalid(rec["code"])
    if t == "closed":
        return Closed()
    raise WireError("unexpected record type %r" % (t,))


# ---------------------------------------------------------------- chunks


class ChunkAssembler:
    """Strict assembly of chunked observations (section 7).

    Feed every physical record; ``feed`` returns the logical records it
    completes.  Retries of an identical chunk are ignored; a chunk that
    changes content, arrives out of order, or puts a header after chunk 0
    raises :class:`WireError`.
    """

    def __init__(self) -> None:
        self._streams: dict[int, dict[int, str]] = {}
        self._done: set[int] = set()

    def feed(self, rec: JSON) -> list[JSON]:
        if rec.get("type") != "chunk":
            return [rec]
        rid = int(rec["rid"])
        i = int(rec["i"])
        canon = json.dumps(rec["parts"], sort_keys=True, separators=(",", ":"))
        chunks = self._streams.setdefault(rid, {})
        if i in chunks:
            if chunks[i] != canon:
                raise WireError("rid %d chunk %d changed content" % (rid, i))
            return []
        if rid in self._done:
            raise WireError("rid %d: chunk %d after completion" % (rid, i))
        if i != len(chunks):
            raise WireError("rid %d: chunk %d out of order" % (rid, i))
        if i != 0 and any(p["p"] == "h" for p in rec["parts"]):
            raise WireError("rid %d: header part in chunk %d" % (rid, i))
        chunks[i] = canon
        if not rec.get("last"):
            return []
        self._done.add(rid)
        # Older streams can no longer be retried usefully; keep memory flat.
        for old in [r for r in self._streams if r < rid]:
            del self._streams[old]
            self._done.discard(old)
        return [_rebuild(rid, chunks)]


def _rebuild(rid: int, chunks: Mapping[int, str]) -> JSON:
    head: dict[str, Any] = {}
    status: dict[str, Any] = {}
    lists: dict[str, list[Any]] = {k: [] for k in
                                   ("cond", "pal", "map", "flag", "under",
                                    "msg", "hist", "win")}
    single: dict[str, Any] = {"cur": None, "need": None}
    texts: dict[tuple[str, Any, Any, str], list[tuple[int, str, bool]]] = {}
    for i in range(len(chunks)):
        for part in json.loads(chunks[i]):
            p = part["p"]
            if p == "h":
                head[part["k"]] = part["val"]
            elif p == "s":
                status[part["k"]] = part["val"]
            elif p in lists:
                lists[p].append(part["val"])
            elif p in single:
                single[p] = part["val"]
            elif p == "t":
                key = (part["k"], part.get("e"), part.get("w"), part["f"])
                texts.setdefault(key, []).append(
                    (part["offset"], part["text"], part["last"]))
            else:
                raise WireError("rid %d: unknown chunk part %r" % (rid, p))
    rec: JSON = {
        "v": head.get("v"), "ch": head.get("ch"), "type": "obs", "d": rid,
        "seq": head.get("seq"), "base": head.get("base"), "s": status,
        "cond": lists["cond"], "pal": lists["pal"], "map": lists["map"],
        "flags": lists["flag"], "under": lists["under"],
        "cur": single["cur"], "msg": lists["msg"], "hist": lists["hist"],
        "windows": lists["win"], "need": single["need"],
    }
    for (kind, ev, wid, _f), slices in texts.items():
        slices.sort(key=lambda s: s[0])
        want = 0
        for offset, text, _last in slices:
            if offset != want:
                raise WireError("rid %d: text slice gap at %d" % (rid, offset))
            want += len(text.encode("utf-8"))
        if not slices[-1][2]:
            raise WireError("rid %d: text slices never end" % rid)
        whole = "".join(s[1] for s in slices)
        if kind in ("msg", "hist"):
            targets = [m for m in rec[kind] if m.get("e") == ev]
            attr = "text"
        else:
            targets = [w for w in rec["windows"] if w.get("w") == wid]
            attr = "title"
        if not targets:
            raise WireError("rid %d: text slices for a missing element" % rid)
        targets[0][attr] = whole
    return rec
