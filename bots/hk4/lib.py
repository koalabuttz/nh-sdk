"""hk4 helpers: thin wrappers over nhsdk.Game for things the raw tier leaves to the script."""

from __future__ import annotations

import re
from typing import Iterable

from nhsdk import Game, AckNeed, KeyNeed, LineNeed, MenuNeed, MenuRow, YnNeed


def find_row(game: Game, pattern: str) -> MenuRow:
    """The first selectable menu row whose text matches the regex."""
    rx = re.compile(pattern, re.I)
    for r in game.menu_rows():
        if r.selectable and rx.search(r.text):
            return r
    raise LookupError("no menu row matches %r; rows: %s"
                      % (pattern, [r.text for r in game.menu_rows() if r.selectable]))


def choose(game: Game, pattern: str) -> None:
    """Select the menu row matching pattern (mode one) and commit."""
    game.select([find_row(game, pattern)])


def ack_all(game: Game, limit: int = 20) -> int:
    """Acknowledge text windows until something else is asked. Returns count."""
    n = 0
    while isinstance(game.need, AckNeed) and n < limit:
        game.ack()
        n += 1
    return n


def answer_yn(game: Game, yes: bool) -> None:
    game.press("y" if yes else "n")


def where(game: Game) -> str:
    """One-line description of what the game is waiting for."""
    need = game.need
    if need is None:
        return "closed"
    prompt = getattr(need, "prompt", "") or ""
    return "%s %s" % (type(need).__name__, prompt)


DIRS = {(-1, -1): "y", (0, -1): "k", (1, -1): "u", (-1, 0): "h",
        (1, 0): "l", (-1, 1): "b", (0, 1): "j", (1, 1): "n"}


def hero(game: Game) -> tuple[int, int]:
    pos = game.obs.cursor
    if pos is None:
        raise LookupError("no cursor")
    return pos


def adjacent_letters(game: Game) -> list[tuple[str, str]]:
    """(direction key, char) for each neighbour showing a monster letter."""
    hx, hy = hero(game)
    out: list[tuple[str, str]] = []
    for (dx, dy), key in DIRS.items():
        x, y = hx + dx, hy + dy
        if 0 <= x < 80 and 0 <= y < 21:
            ch = game.obs.cell(x, y).char
            if ch.isalpha() or ch in "&':;":
                out.append((key, ch))
    return out


def hp(game: Game) -> tuple[int, int]:
    return (int(game.obs.status_text("hitpoints") or 0),
            int(game.obs.status_text("hitpoints-max") or 1))


def clear_prompts(game: Game, limit: int = 30) -> None:
    """Acknowledge --More-- and text windows; escape stray menus."""
    n = 0
    while game.need is not None and n < limit:
        kind = type(game.need).__name__
        if kind == "AckNeed":
            game.ack()
        elif kind == "MenuNeed":
            game.cancel()
        elif kind == "YnNeed":
            game.cancel()
        elif kind == "KeyNeed" and game.need.kind == "command":
            return
        else:
            game.cancel()
        n += 1


def pray(game: Game) -> None:
    game.press("#")
    game.type("pray")
    if type(game.need).__name__ == "YnNeed":
        game.press("y")
    clear_prompts(game)


def engrave_elbereth(game: Game) -> bool:
    """E - Elbereth in the dust. Returns True if the line was typed."""
    game.press("E")
    for _ in range(6):
        need = game.need
        kind = type(need).__name__
        if kind == "YnNeed":
            p = str(getattr(need, "prompt", "") or "").lower()
            if "write with" in p:
                game.press("-")
            elif "add to" in p:
                game.press("n")
            else:
                game.press("n")
        elif kind == "AckNeed":
            game.ack()
        elif kind == "LineNeed":
            game.type("Elbereth")
            clear_prompts(game)
            return True
        else:
            game.cancel()
            return False
    return False
