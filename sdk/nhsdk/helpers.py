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

from .game import Game
from .record import Mark, Outcome
from .wire import AckNeed, KeyNeed, MenuNeed, Need, PositionNeed

Reason = Literal[
    "done",            # the helper did what it was asked
    "arrived",         # travel: the hero is on the target square
    "stopped",         # travel: the hero moved but the game stopped short
    "no_progress",     # nothing moved and no time passed; see the messages
    "not_found",       # travel_to: the game found no such map feature
    "prompt",          # a request the helper does not answer is open
    "not_at_command",  # the helper needs the command prompt; nothing was sent
    "limit",           # the helper's own bound was reached
    "closed",          # the episode ended
]


@dataclass(frozen=True, slots=True)
class Result:
    """Why a helper stopped, with the evidence.

    ``ok`` is True only for ``done`` and ``arrived``.  ``outcome`` covers
    every action the helper sent, so ``result.outcome.messages`` holds what
    the game said.  ``need`` is the request now open (see ``prompt``),
    ``text`` is what ``look`` and ``here`` read, and ``target`` is the square
    ``travel`` aimed at.
    """

    ok: bool
    reason: Reason
    outcome: Outcome
    text: str = ""
    target: tuple[int, int] | None = None

    @property
    def need(self) -> Need | None:
        return self.outcome.need

    def __bool__(self) -> bool:
        return self.ok

    def __str__(self) -> str:
        head = "%s (%s)" % (self.reason, "ok" if self.ok else "not ok")
        if self.target is not None:
            head += " target=%s" % (self.target,)
        if self.text:
            head += "\n  text: " + self.text.replace("\n", "\n        ")
        return head + "\n  " + str(self.outcome).replace("\n", "\n  ")


def _finish(game: Game, mark: Mark, reason: Reason, ok: bool = False,
            text: str = "", target: tuple[int, int] | None = None) -> Result:
    out = game.since(mark)
    if out.closed and reason not in ("done", "arrived"):
        reason, ok = "closed", False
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


def _after_travel(game: Game, mark: Mark, target: tuple[int, int]) -> Result:
    if game.need is None:
        return _finish(game, mark, "closed", target=target)
    if not game.at_command:
        return _finish(game, mark, "prompt", target=target)
    if game.obs.hero == target:
        return _finish(game, mark, "arrived", ok=True, target=target)
    out = game.since(mark)
    if not out.moved:
        return Result(False, "no_progress", out, target=target)
    return Result(False, "stopped", out, target=target)


def travel(game: Game, x: int, y: int) -> Result:
    """Travel to ``(x, y)`` with the game's own ``_`` command.

    The game finds the path, and it stops the travel itself when something
    needs attention (a monster comes into view, a door is closed, the path
    runs out).  One call is one travel command; nothing is retried:

    * ``arrived``: the hero is on ``(x, y)``.
    * ``stopped``: the hero moved but stopped short; ``result.outcome.messages``
      often says why.  Calling again continues from there.
    * ``no_progress``: the hero did not move.  A turn may still have passed
      (``result.outcome.took_time``): when the game knows no way to the
      square (it is unexplored, or behind a closed door or a boulder) the
      hero stands still for a turn, often with no message.  A closed door
      ("That door is closed."), a peaceful monster in the way, or a monster
      holding the hero also end here.  Calling again repeats the same thing;
      open the way or pick another square.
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
    said = [x.text for x in game.log.since(cursor)]
    cur = game.obs.cursor
    if any(t.startswith("Can't find dungeon feature") for t in said) or cur is None:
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
    said = [x.text for x in game.log.since(cursor)]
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
    does not classify the answer.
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


__all__ = ["Reason", "Result", "settle", "travel", "travel_to", "look", "here"]
