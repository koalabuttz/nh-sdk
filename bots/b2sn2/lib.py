from __future__ import annotations
from collections import deque
from typing import Callable
from nhsdk import Game, KeyNeed, YnNeed, AckNeed, MenuNeed, LineNeed, PositionNeed, GameOver

DIRS = {"h": (-1, 0), "l": (1, 0), "k": (0, -1), "j": (0, 1),
        "y": (-1, -1), "u": (1, -1), "b": (-1, 1), "n": (1, 1)}
WALKABLE = set(".#<>{_^'+|-") - set("|-+")  # doors handled separately


def hp(game: Game) -> tuple[int, int]:
    s = game.obs.status
    return int(s["hitpoints"].text), int(s["hitpoints-max"].text)


def clear(game: Game) -> None:
    """Dismiss --More-- and stray prompts until a command prompt."""
    for _ in range(30):
        n = game.need
        if n is None:
            return
        if isinstance(n, AckNeed):
            game.ack()
        elif isinstance(n, KeyNeed) and n.kind == "command":
            return
        else:
            game.cancel()


def hero(game: Game) -> tuple[int, int] | None:
    c = game.obs.cursor
    return (c[0], c[1]) if c else None


def rows(game: Game) -> list[str]:
    return game.obs.rows()


def at(game: Game, x: int, y: int) -> str:
    r = rows(game)
    if 0 <= y < len(r) and 0 <= x < len(r[y]):
        return r[y][x]
    return " "


def monsters(game: Game, pet_ok: bool = False) -> list[tuple[int, int, str]]:
    out: list[tuple[int, int, str]] = []
    h = hero(game)
    for y, r in enumerate(rows(game)):
        for x, ch in enumerate(r):
            if ch.isalpha() or ch in "&@';:" and (x, y) != h:
                if (x, y) == h:
                    continue
                out.append((x, y, ch))
    return out


def passable(game: Game, x: int, y: int) -> bool:
    ch = at(game, x, y)
    if ch in " `":
        return False
    if ch in "|-":
        return game.obs.cell(x, y).color == "brown"  # open door is brown
    return True


def is_door(game: Game, x: int, y: int) -> bool:
    ch = at(game, x, y)
    if ch == "@" and hero(game) == (x, y):
        if (at(game, x - 1, y) in "|-" and at(game, x + 1, y) in "|-") or \
           (at(game, x, y - 1) in "|-" and at(game, x, y + 1) in "|-"):
            return True
    return ch in "+'" or (ch in "|-" and game.obs.cell(x, y).color == "brown")


def bfs(game: Game, goal_fn: Callable[[int, int], bool]) -> str | None:
    """First step key toward the nearest cell (not hero's) satisfying goal_fn."""
    h = hero(game)
    if h is None:
        return None
    seen: dict[tuple[int, int], tuple[int, int] | None] = {h: None}
    q: deque[tuple[int, int]] = deque([h])
    while q:
        p = q.popleft()
        if p != h and goal_fn(p[0], p[1]):
            cur = p
            while True:
                prev = seen[cur]
                if prev is None or prev == h:
                    break
                cur = prev
            for k, (dx, dy) in DIRS.items():
                if (h[0] + dx, h[1] + dy) == cur:
                    return k
            return None
        for k, (dx, dy) in DIRS.items():
            nx, ny = p[0] + dx, p[1] + dy
            if (nx, ny) in seen or not (0 <= ny < 21 and 0 <= nx < 80):
                continue
            if not passable(game, nx, ny):
                continue
            if dx and dy and (is_door(game, nx, ny) or is_door(game, p[0], p[1])):
                continue
            seen[(nx, ny)] = p
            q.append((nx, ny))
    return None
