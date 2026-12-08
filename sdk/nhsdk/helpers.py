"""The helper tier: short, honest wrappers over raw ``Game`` calls.

Each helper is a few raw calls an agent could write itself, and each one's
source is meant to be read and copied when it does not fit.  The rules they
follow:

* They make no gameplay decisions.  ``travel`` lets the game find the path;
  ``settle`` acknowledges ``--More--`` and never answers a question.
* They return a :class:`Result` that says why they stopped, and claim
  success only on evidence (the hero is on the target square; the game is
  back at the command prompt).
* They never loop without a bound, and none of them runs implicitly before
  another: call ``settle`` yourself when you want it.

They were chosen from what burned time in two batches of agent play
(see ``doc/nh-sdk/design.md``); add to them the same way.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import re

from .game import Game
from .overview import Overview, parse_overview
from .record import Mark, Outcome
from .shop import ShopInfo
from .wire import (
    AckNeed, Fact, KeyNeed, MenuNeed, MenuRow, Need, Obs, PositionNeed,
)

Reason = Literal[
    "done",            # the helper did what it was asked
    "arrived",         # travel: the hero is on the target square
    "stopped",         # travel: the hero moved but the game stopped short
    "no_progress",     # travel: the hero did not move; see the messages
    "door",            # travel: a closed door stopped it ("That door is closed.")
    "trap",            # travel: the only way on the map leads over a known trap
    "blocked",         # travel: a monster or boulder in the way stopped it
    "not_found",       # travel_to: the game found no such map feature
    "prompt",          # a request the helper does not answer is open
    "not_at_command",  # the helper needs the command prompt; nothing was sent
    "limit",           # the helper's own bound was reached
    "closed",          # the episode ended
    "dead",            # the hero died; the end-of-game questions are open: finish()
    "alive",           # finish: the hero has not died, nothing was sent
]


@dataclass(frozen=True, slots=True)
class Result:
    """Why a helper stopped, with the evidence.

    ``ok`` is True only for ``done`` and ``arrived``.  ``outcome`` covers
    every action the helper sent, so ``result.outcome.messages`` holds what
    the game said.  ``need`` is the request now open (see ``prompt``),
    ``text`` is what ``look``, ``here`` and ``inventory`` read, ``target`` is
    the square ``travel`` aimed at, ``blocker`` the square that stopped it
    (the closed door, or the pet in the way) when one neighbour of the hero
    fits, and ``rows`` the item rows ``inventory`` read.
    """

    ok: bool
    reason: Reason
    outcome: Outcome
    text: str = ""
    target: tuple[int, int] | None = None
    blocker: tuple[int, int] | None = None
    rows: tuple[MenuRow, ...] = ()

    @property
    def need(self) -> Need | None:
        return self.outcome.need

    def __bool__(self) -> bool:
        return self.ok

    def __str__(self) -> str:
        head = "%s (%s)" % (self.reason, "ok" if self.ok else "not ok")
        if self.target is not None:
            head += " target=%s" % (self.target,)
        if self.blocker is not None:
            head += " blocker=%s" % (self.blocker,)
        if self.text:
            head += "\n  text: " + self.text.replace("\n", "\n        ")
        return head + "\n  " + str(self.outcome).replace("\n", "\n  ")


def _finish(game: Game, mark: Mark, reason: Reason, ok: bool = False,
            text: str = "", target: tuple[int, int] | None = None) -> Result:
    out = game.since(mark)
    if out.closed and reason not in ("done", "arrived"):
        reason, ok = "closed", False
    elif game.dying and reason not in ("done", "arrived", "dead"):
        reason, ok = "dead", False
    return Result(ok, reason, out, text, target)


# ---------------------------------------------------------------- settle


def settle(game: Game, limit: int = 30) -> Result:
    """Acknowledge ``--More--`` and display-only windows until the command prompt.

    Stops, without answering, at any yes/no, menu, line, position, direction
    or key request: those are choices, and a wrong default answer is how
    batch-2 bots cancelled a prayer and refused a vapour cloud 1,700 times.
    Returns ``done`` at the command prompt, ``prompt`` with ``result.need``
    at a question, ``limit`` after ``limit`` acknowledgements, ``closed``
    when the episode ends.  A menu with mode ``"none"`` only displays, so it
    is dismissed like a text window.
    """
    m = game.mark()
    for _ in range(limit):
        need = game.need
        if need is None:
            return _finish(game, m, "closed")
        if game.dying:
            return _finish(game, m, "dead")
        if isinstance(need, KeyNeed) and need.kind == "command":
            return _finish(game, m, "done", ok=True)
        if isinstance(need, AckNeed):
            game.ack()
        elif isinstance(need, MenuNeed) and need.mode == "none":
            game.select([])
        else:
            return _finish(game, m, "prompt")
    if game.at_command:
        return _finish(game, m, "done", ok=True)
    return _finish(game, m, "limit")


# ---------------------------------------------------------------- travel


# What the game says when something stops a step (src/hack.c test_move,
# src/uhitm.c attack_checks, src/hack.c moverock).
_DOOR = re.compile(r"^(That door is closed\.|This door is locked\.)")
_BLOCKED = re.compile(r"is in the way!|is in your way\.|doesn't seem to move!"
                      r"|boulder|You try to move")
_PET_WAY = re.compile(r"^You stop\.\s+Your .* is in the way!")


def _neighbour(game: Game, want: Fact, char: str | None = None
               ) -> tuple[int, int] | None:
    """The one neighbour of the hero carrying ``want`` (and showing ``char``)."""
    hero = game.obs.hero
    if hero is None:
        return None
    hx, hy = hero
    hits = [(x, y) for x, y in game.obs.where(want)
            if max(abs(x - hx), abs(y - hy)) == 1
            and (char is None or game.obs.cell(x, y).char == char)]
    return hits[0] if len(hits) == 1 else None


def _after_travel(game: Game, mark: Mark, target: tuple[int, int]) -> Result:
    if game.need is None:
        return _finish(game, mark, "closed", target=target)
    if not game.at_command:
        return _finish(game, mark, "prompt", target=target)
    if game.obs.hero == target:
        return _finish(game, mark, "arrived", ok=True, target=target)
    out = game.since(mark)
    said = [m.text for m in out.messages]
    if any(_DOOR.search(t) for t in said):
        return Result(False, "door", out, target=target,
                      blocker=_neighbour(game, Fact.DOOR, "+"))
    if any(_BLOCKED.search(t) for t in said):
        pet = (_neighbour(game, Fact.PET)
               if any(_PET_WAY.search(t) for t in said) else None)
        return Result(False, "blocked", out, target=target, blocker=pet)
    trap = _trap_in_the_way(game.obs, target)
    if trap is not None:
        return Result(False, "trap", out, target=target, blocker=trap)
    if not out.moved:
        return Result(False, "no_progress", out, target=target)
    return Result(False, "stopped", out, target=target)


_WALLS = "|- "
_TRAP = "^"


def _trap_in_the_way(obs: Obs, target: tuple[int, int]) -> tuple[int, int] | None:
    """The known trap that is the only way to ``target`` on the map, or None.

    The game's travel never walks over a trap the hero has seen, and says
    nothing when that is why it stops (``src/hack.c``, ``test_move``).  This
    reads the displayed map: it finds the shortest way from the hero to
    ``target`` over squares that are not walls, not unexplored and not
    traps, and when there is none but there is one over traps, returns the
    first trap on that way.  It is evidence from the map, not from the game:
    a boulder, water or a closed door the map does not show can also stop
    travel, and a trap that is not drawn is not counted.
    """
    hero = obs.hero
    if hero is None or hero == target:
        return None

    def open_(x: int, y: int, traps: bool) -> bool:
        if not (0 <= x < 80 and 0 <= y < 21):
            return False
        c = obs.cell(x, y).char
        if c == _TRAP:
            return traps
        if c in _WALLS:
            return bool(obs.fact(x, y) & Fact.DOOR) and c != " "
        return c != "}"

    def path(traps: bool) -> list[tuple[int, int]] | None:
        prev: dict[tuple[int, int], tuple[int, int] | None] = {hero: None}
        queue = [hero]
        for cx, cy in queue:
            if (cx, cy) == target:
                break
            here_door = bool(obs.fact(cx, cy) & Fact.DOOR)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    nx, ny = cx + dx, cy + dy
                    if (dx == 0 and dy == 0) or (nx, ny) in prev:
                        continue
                    if not open_(nx, ny, traps) and (nx, ny) != hero:
                        continue
                    if dx and dy and (here_door or (
                            0 <= nx < 80 and 0 <= ny < 21
                            and obs.fact(nx, ny) & Fact.DOOR)):
                        continue            # no diagonal steps through doorways
                    prev[(nx, ny)] = (cx, cy)
                    queue.append((nx, ny))
        if target not in prev:
            return None
        way: list[tuple[int, int]] = []
        at: tuple[int, int] | None = target
        while at is not None:
            way.append(at)
            at = prev[at]
        return way[::-1]

    if path(False) is not None:
        return None
    way = path(True)
    if way is None:
        return None
    for sq in way:
        if obs.cell(*sq).char == _TRAP:
            return sq
    return None


def travel(game: Game, x: int, y: int) -> Result:
    """Travel to ``(x, y)`` with the game's own ``_`` command.

    The game finds the path, and it stops the travel itself when something
    needs attention (a monster comes into view, a door is closed, the path
    runs out).  Travel never opens a door: the game skips its automatic
    door opening while running or travelling (``src/hack.c``, ``test_move``).
    One call is one travel command; nothing is retried:

    * ``arrived``: the hero is on ``(x, y)``.
    * ``door``: a closed door is in the path ("That door is closed.", or
      "This door is locked.").  ``result.blocker`` is the door when one
      closed door (``+`` with ``Fact.DOOR``) is next to the hero.  Step into
      it with its direction key, which opens it, or use ``o``; then travel
      again.  Calling travel again without that repeats the same stop.
    * ``blocked``: a monster or a boulder is in the way ("You stop.  Your
      little dog is in the way!", "... doesn't seem to move!", a boulder
      that will not move).  ``result.blocker`` is the pet when the message
      names yours and one pet is next to the hero.  A pet usually swaps
      places on the next try; a peaceful or a stuck monster does not.
    * ``stopped``: the hero moved but stopped short for another reason;
      ``result.outcome.messages`` often says why.  Calling again continues
      from there.
    * ``no_progress``: the hero did not move and the game named no door or
      blocker.  A turn may still have passed (``result.outcome.took_time``):
      when the game knows no way to the square (it is unexplored, or behind
      a door or boulder it has not reached) the hero stands still for a turn,
      often with no message.  A monster holding the hero also ends here.
      Calling again repeats the same thing; pick another square.
    * ``prompt``: travel ended at a request (``--More--``, a question).  Use
      ``settle`` for ``--More--``; answer a question yourself.
    * ``not_at_command``: the game was not at the command prompt.
    """
    m = game.mark()
    if not game.at_command:
        return _finish(game, m, "not_at_command", target=(x, y))
    game.press("_")
    if not isinstance(game.need, PositionNeed):
        return _finish(game, m, "prompt", target=(x, y))
    game.position(x, y)
    return _after_travel(game, m, (x, y))


def travel_to(game: Game, symbol: str) -> Result:
    """Travel to the next map feature drawn as ``symbol``, such as ``">"``.

    This is the game's own feature search in the travel prompt: it finds
    stairs, altars, fountains and the like even under an object or a monster,
    and on the hero's own square, which the map cannot show.  Several
    features with one symbol (two down staircases on a Mines branch level)
    are visited in screen order from the travel cursor; ``result.target``
    says which one was chosen.  ``not_found`` means the game knows no such
    feature on this level.  Otherwise it returns like :func:`travel`.
    """
    m = game.mark()
    if len(symbol) != 1:
        raise ValueError("a map symbol is one character: %r" % symbol)
    if not game.at_command:
        return _finish(game, m, "not_at_command")
    game.press("_")
    if not isinstance(game.need, PositionNeed):
        return _finish(game, m, "prompt")
    cursor = game.log.cursor
    game.press(symbol)
    said = [x.text for x in game.log.since(cursor, free=True)]
    cur = game.obs.cursor
    # the game never matches doors, walls or floor ("Unknown direction: '+'
    # (use 'h', 'j', ...)"): for those the answer is "no such feature"
    if cur is None or any(t.startswith(("Can't find dungeon feature",
                                        "Unknown direction"))
                          for t in said):
        game.cancel()
        return _finish(game, m, "not_found")
    if not isinstance(game.need, PositionNeed):
        return _finish(game, m, "prompt", target=cur)
    if game.obs.hero == cur:
        game.cancel()
        return _finish(game, m, "arrived", ok=True, target=cur)
    game.position(*cur)
    return _after_travel(game, m, cur)


# ---------------------------------------------------------------- look


def _read_until_command(game: Game, mark: Mark, cursor: int,
                        limit: int = 20) -> Result:
    """Collect what the game shows (messages, text windows) back to the prompt."""
    lines: list[str] = []
    for _ in range(limit):
        if isinstance(game.need, AckNeed):
            body = game.text()
            if body.strip():
                lines.append(body.strip("\n"))
            game.ack()
            continue
        break
    said = [x.text for x in game.log.since(cursor, free=True)]
    text = "\n".join(said + lines)
    if game.need is None:
        return _finish(game, mark, "closed", text=text)
    if not game.at_command:
        return _finish(game, mark, "prompt", text=text)
    return _finish(game, mark, "done", ok=True, text=text)


def look(game: Game, x: int, y: int) -> Result:
    """Farlook ``(x, y)`` with ``;`` and return the game's words as ``text``.

    The text is what the game says about the square, such as
    ``"d  a jackal"``, ``"f  tame kitten"``, ``"@  peaceful watchman"`` or
    ``"`  statue of a newt"``.  Farlook takes no game time.  The helper
    does not classify the answer.  Its lines are kept out of
    ``game.log.since``/``last`` (they are tagged ``source="look"``), so a
    script that looks every turn does not bury what happened.
    """
    m = game.mark()
    if not game.at_command:
        return _finish(game, m, "not_at_command", target=(x, y))
    game.press(";")
    if not isinstance(game.need, PositionNeed):
        return _finish(game, m, "prompt", target=(x, y))
    cursor = game.log.cursor
    game.position(x, y)
    r = _read_until_command(game, m, cursor)
    return Result(r.ok, r.reason, r.outcome, r.text, (x, y))


def here(game: Game) -> Result:
    """Look at the hero's own square with ``:`` and return the text.

    This is how to see what the ``@`` covers: stairs ("There is a staircase
    down here."), an altar, objects ("You see here a dagger.", or a list).
    Takes no game time.
    """
    m = game.mark()
    if not game.at_command:
        return _finish(game, m, "not_at_command")
    cursor = game.log.cursor
    game.press(":")
    return _read_until_command(game, m, cursor)


# ---------------------------------------------------------------- inventory


def inventory(game: Game) -> Result:
    """Read the inventory with ``i`` and close it again; takes no time.

    In NetHack 5.0 ``i`` opens a pick-one menu (choosing an item offers
    actions for it), so ``settle`` rightly stops there.  This helper reads
    the menu and cancels it.  ``result.rows`` holds one :class:`MenuRow` per
    item: ``row.letter`` is the inventory letter (``"a"``) and ``row.text``
    the item without it (``"a +1 spear (weapon in right hand)"``).
    ``result.text`` is the whole list as the game shows it, with the
    letters and the class headers ("Weapons", "Comestibles").  The helper
    does not interpret the items.
    """
    m = game.mark()
    if not game.at_command:
        return _finish(game, m, "not_at_command")
    game.press("i")
    need = game.need
    if isinstance(need, MenuNeed):
        rows = tuple(r for r in game.menu_rows()
                     if r.selectable and r.letter is not None)
        text = game.text()
        game.cancel()
        r = _finish(game, m, "done" if game.at_command else "prompt",
                    ok=game.at_command, text=text)
        return Result(r.ok, r.reason, r.outcome, r.text, rows=rows)
    # an empty inventory is a message ("Not carrying anything."), and some
    # interfaces show a text window
    cursor = m.log_cursor
    return _read_until_command(game, m, cursor)


# ---------------------------------------------------------------- overview


@dataclass(frozen=True, slots=True)
class OverviewResult(Result):
    """A :class:`Result` that also carries the parsed ``^O`` overview."""

    overview: Overview | None = None


def overview(game: Game) -> OverviewResult:
    """Read the ``^O`` dungeon overview and parse it; takes no game time.

    ``result.overview`` has one section per branch the hero has been in
    (``section.name`` is ``"The Dungeons of Doom"``, ``"The Gnomish Mines"``,
    ...), the levels listed under it, the level marked "<- You are here."
    and the branch stairs seen (``overview.branch_stairs("mines")``).
    ``overview.branch`` is the branch the hero is in now and
    ``overview.in_mines`` says whether that is the Gnomish Mines: do not
    match "Mines" in the raw text, the line "Stairs down to The Gnomish
    Mines." appears on a main-dungeon level.  ``result.text`` is the raw
    text.  The overview only lists levels with something of interest, but
    always the one the hero is on.
    """
    m = game.mark()
    if not game.at_command:
        return OverviewResult(False, "not_at_command", game.since(m))
    cursor = game.log.cursor
    game.press("^O")
    text = ""
    need = game.need
    if isinstance(need, (MenuNeed, AckNeed)):
        text = game.text()
        if isinstance(need, MenuNeed):
            game.cancel()
        else:
            game.ack()
    r = _read_until_command(game, m, cursor)
    if not text:
        text = r.text
    if not r.ok:
        return OverviewResult(False, r.reason, r.outcome, text)
    return OverviewResult(True, "done", r.outcome, text,
                          overview=parse_overview(text.splitlines()))


# ---------------------------------------------------------------- finish


def finish(game: Game) -> Result:
    """After death: answer the end-of-game questions and read the ending.

    When the hero dies the game asks "Do you want your possessions
    identified?" and a few more questions; any other action then raises
    ``GameOver``.  This answers them with ``n``, acknowledges the text
    windows (the tombstone among them) and returns ``closed``;
    ``result.text`` is the ending ("Tombstone: Agent, 0 Au, killed by a
    jackal", "You died in ...", one line each), also kept in
    ``game.ending`` and ``game.log``.  If the hero is alive nothing is
    sent and the reason is ``alive``.  ``nhsdk run`` calls this for you when
    a script ends with the hero dead.
    """
    m = game.mark()
    if game.closed:
        return Result(True, "closed", game.since(m), "\n".join(game.ending))
    if not game.dying:
        return Result(False, "alive", game.since(m))
    game.finish()
    return Result(game.closed, "closed", game.since(m), "\n".join(game.ending))


# ---------------------------------------------------------------- shop


@dataclass(frozen=True, slots=True)
class ShopResult(Result):
    """A :class:`Result` that also carries the shop the hero is in."""

    shop: ShopInfo | None = None


def shop_bill(game: Game) -> ShopResult:
    """Read the bill now (``Iu``, free) and return ``obs.shop`` refreshed.

    ``game.obs.shop`` already follows the bill; call this to be sure after
    something the messages did not announce.  ``result.shop`` is None when
    the hero is not in a shop (``not_found``).  ``shop.unpaid`` lists the
    unpaid items, ``shop.unpaid_total`` their price, ``shop.fees`` the usage
    fees announced since entry and ``shop.owes`` the sum.
    """
    m = game.mark()
    if not game.at_command:
        return ShopResult(False, "not_at_command", game.since(m))
    if game.obs.shop is None:
        return ShopResult(False, "not_found", game.since(m))
    game._bill_stale = True
    game._refresh_bill()
    out = game.since(m)
    return ShopResult(True, "done", out, shop=game.obs.shop)


__all__ = ["Reason", "Result", "settle", "travel", "travel_to", "look", "here",
           "inventory", "OverviewResult", "overview", "finish", "ShopResult",
           "shop_bill"]
