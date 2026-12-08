"""Shop awareness from what a player sees: the entry message and ``Iu``.

``obs.shop`` is a :class:`ShopInfo` while the hero is in a shop, otherwise
None.  Everything in it is something a human at the keyboard reads:

* the shop's owner and kind come from the entry message ("Asidonhopo, welcome
  to Kostas's general store!", or "You enter Kostas's general store!" when
  the hero is deaf);
* the unpaid items and their prices come from the ``Iu`` command (inventory,
  class "unpaid"), which takes no game time;
* usage fees come from the shopkeeper's own words ("Usage fee, 5 zorkmids.").

Nothing hidden is read: whether the shopkeeper is peaceful stays a farlook
question (``look``).  The game prints no message when the hero walks out of
a shop that nothing is owed to, so "left the shop" is inferred, and it is the
one soft spot: the hero is taken to have left when it changes level, when it
stands beyond the shop's door on the side it came in from, or when the game
says it stole or escaped.  A teleport or a fall that stays on the level and
lands on the inside half-plane of the door's wall is not noticed.

The bill is read automatically at a command prompt when the last command's
messages mention money or unpaid goods, so ``obs.shop.unpaid`` follows
picking up, dropping and paying.  ``shop_bill(game)`` in ``nhsdk`` reads it
on demand.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Sequence

if TYPE_CHECKING:
    from .game import Game

# "Hello, Agent!  Welcome to Kostas's general store!" ("Welcome again to" on
# later visits).  The greeting word varies; the owner may end in s (Kostas').
_WELCOME = re.compile(
    r"Welcome( again)? to (?P<owner>.+?)'s? (?P<kind>[A-Za-z' -]+?)[!.]\"?\s*$")
# deaf or mute shopkeeper: "You enter Kostas's general store again!"
_ENTER = re.compile(
    r"^You enter (?P<owner>.+?)'s? (?P<kind>[A-Za-z' -]+?)( again)?!\"?\s*$")
_FEE = re.compile(
    r"(?:Usage fee|(?:Emptying that )?will cost you|You owe(?: an additional)?)"
    r"[, ]+(\d+) ")
_GONE = re.compile(r"^You (escaped the shop without paying!|stole \d+ )")
# anything that can change the bill
_BILLISH = re.compile(
    r"zorkmid|\bZm\b|unpaid|You owe|Usage fee|pay|bought|sold|stole|"
    r"shopkeeper|Thank you for shopping", re.IGNORECASE)
# an Iu line: "d - a dagger                    4 zorkmids"
_LINE = re.compile(r"^(?P<l>\S) - (?P<text>.*?)\s+(?P<n>\d+) \S+\.?\s*$")


@dataclass(frozen=True, slots=True)
class BillItem:
    """One unpaid item as ``Iu`` lists it."""

    letter: str | None      # inventory letter; None for contents of a pack
    text: str               # the item as named ("a +0 dagger (unpaid)")
    cost: int               # what the shopkeeper wants for it


@dataclass(frozen=True, slots=True)
class ShopInfo:
    """The shop the hero is in.

    ``unpaid_total`` is the sum of the ``Iu`` prices; ``fees`` adds the usage
    fees the shopkeeper announced since the hero came in (a fee is not on
    ``Iu``); ``owes`` is their sum.  ``bill_known`` is False until the bill
    has been read after the last thing that could change it.
    """

    owner: str                          # "Kostas"
    kind: str                           # "general store", "delicatessen", ...
    revisit: bool = False               # the greeting said "again"
    unpaid: tuple[BillItem, ...] = ()
    unpaid_total: int = 0
    fees: int = 0
    bill_known: bool = False
    door: tuple[int, int] | None = field(default=None, compare=False)
    outside: tuple[int, int] | None = field(default=None, compare=False)

    @property
    def name(self) -> str:
        return "%s's %s" % (self.owner, self.kind)

    @property
    def owes(self) -> int:
        return self.unpaid_total + self.fees


def parse_entry(text: str) -> tuple[str, str, bool] | None:
    """``(owner, kind, revisit)`` from a shop entry message, or None."""
    m = _WELCOME.search(text)
    if m is not None:
        return m["owner"], m["kind"].strip(), bool(m[1])
    m = _ENTER.match(text)
    if m is not None:
        return m["owner"], m["kind"].strip(), text.rstrip("!").endswith("again")
    return None


def parse_bill(lines: Sequence[str]) -> tuple[tuple[BillItem, ...], int]:
    """The items and the total from the lines ``Iu`` printed."""
    items: list[BillItem] = []
    total: int | None = None
    for raw in lines:
        m = _LINE.match(raw.strip())
        if m is None:
            continue
        if m["l"] == "*":
            total = int(m["n"])
        else:
            letter = None if m["l"] == ">" else m["l"]
            items.append(BillItem(letter, m["text"].strip(), int(m["n"])))
    return tuple(items), total if total is not None else sum(i.cost for i in items)


class ShopTracker:
    """Follows the entry messages, the hero's position and the level."""

    def __init__(self) -> None:
        self.shop: ShopInfo | None = None
        self._depth: int | None = None
        self._prev: tuple[int, int] | None = None

    def update(self, messages: Sequence[str], hero: tuple[int, int] | None,
               depth: int | None, fresh: Sequence[str]) -> tuple[ShopInfo | None, bool]:
        """Digest one snapshot; returns ``(shop, bill_may_have_changed)``.

        ``messages`` is every message on screen, ``fresh`` the ones not seen
        before.
        """
        if depth is not None and self._depth is not None and depth != self._depth:
            self.shop = None
        if depth is not None:
            self._depth = depth
        stale = False
        for t in fresh:
            entry = parse_entry(t)
            if entry is not None:
                door = hero
                outside = self._prev if (
                    hero is not None and self._prev is not None
                    and max(abs(hero[0] - self._prev[0]),
                            abs(hero[1] - self._prev[1])) == 1
                    and (hero[0] == self._prev[0] or hero[1] == self._prev[1])
                ) else None
                self.shop = ShopInfo(entry[0], entry[1], entry[2], bill_known=True,
                                     door=door, outside=outside)
                continue
            if self.shop is None:
                continue
            if _GONE.match(t):
                self.shop = None
                continue
            if t.startswith("Thank you for shopping") or " nods " in t:
                self.shop = replace(self.shop, fees=0)
            m = _FEE.search(t)
            if m is not None:
                self.shop = replace(self.shop, fees=self.shop.fees + int(m[1]))
            if _BILLISH.search(t):
                stale = True
        s = self.shop
        if s is not None and hero is not None and s.door is not None \
                and s.outside is not None and hero != s.door:
            ox, oy = s.outside[0] - s.door[0], s.outside[1] - s.door[1]
            if (hero[0] - s.door[0]) * ox + (hero[1] - s.door[1]) * oy > 0:
                self.shop = None       # beyond the door on the street side
        if hero is not None:
            self._prev = hero
        if self.shop is not None and stale:
            self.shop = replace(self.shop, bill_known=False)
        return self.shop, stale and self.shop is not None

    def set_bill(self, items: tuple[BillItem, ...], total: int) -> None:
        if self.shop is not None:
            self.shop = replace(self.shop, unpaid=items, unpaid_total=total,
                                bill_known=True)


def read_unpaid(game: Game) -> tuple[tuple[BillItem, ...], int] | None:
    """Run ``Iu`` and read the answer; None when the game is not at a command.

    Takes no game time.  The caller closes any window it opened: this leaves
    the game at the command prompt.
    """
    from .wire import AckNeed, MenuNeed

    if not game.at_command:
        return None
    cursor = game.log.cursor
    game.press("I")
    need = game.need
    if not isinstance(need, MenuNeed):
        _back_to_command(game)
        return (), 0
    pick = [r for r in game.menu_rows()
            if r.selectable and r.letter == "u" and "unpaid" in r.text.lower()]
    if not pick:
        game.cancel()
        return (), 0
    game.select([pick[0]])
    lines: list[str] = []
    for _ in range(10):
        need = game.need
        if isinstance(need, AckNeed):
            lines += game.text().splitlines()
            game.ack()
        elif isinstance(need, MenuNeed):
            lines += game.text().splitlines()
            game.cancel()
        else:
            break
    lines += [m.text for m in game.log.since(cursor, free=True)]
    _back_to_command(game)
    return parse_bill(lines)


def _back_to_command(game: Game) -> None:
    from .wire import AckNeed, MenuNeed

    for _ in range(10):
        need = game.need
        if game.at_command or need is None:
            return
        if isinstance(need, AckNeed):
            game.ack()
        elif isinstance(need, MenuNeed):
            game.cancel()
        else:
            game.cancel()
