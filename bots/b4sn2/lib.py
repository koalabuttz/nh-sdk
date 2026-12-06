# mypy: ignore-errors
from __future__ import annotations
from collections import deque
from nhsdk import Game, settle, travel, travel_to, look, Fact, YnNeed, MenuNeed, AckNeed, KeyNeed, InvalidAction

DIRS = {"h": (-1, 0), "l": (1, 0), "k": (0, -1), "j": (0, 1),
        "y": (-1, -1), "u": (1, -1), "b": (-1, 1), "n": (1, 1)}
WALLS = set("|-")
PASS = set(".#<>{_+^\"") 


def rows(game: Game) -> list[str]:
    return game.obs.rows()


def passable(game: Game, x: int, y: int, r: list[str]) -> bool:
    c = r[y][x]
    if c == " ":
        return False
    if c in WALLS:
        col = game.obs.cell(x, y).color
        return str(col) in ("yellow", "brown")  # open door guess
    return True


def doorlike(x, y, r):
    def w(a, b):
        return 0 <= a < 80 and 0 <= b < 21 and r[b][a] in "|-"
    return (w(x-1, y) and w(x+1, y)) or (w(x, y-1) and w(x, y+1))


def bfs(game: Game, bad: set[tuple[int, int]]):
    r = rows(game)
    hx, hy = game.obs.hero
    dist = {(hx, hy): None}
    q = deque([(hx, hy)])
    order = []
    while q:
        x, y = q.popleft()
        order.append((x, y))
        for dx, dy in DIRS.values():
            nx, ny = x + dx, y + dy
            if not (0 <= nx < 80 and 0 <= ny < 21) or (nx, ny) in dist:
                continue
            if not passable(game, nx, ny, r):
                continue
            ch = r[ny][nx]
            if dx and dy and (doorlike(x, y, r) or doorlike(nx, ny, r)):
                continue
            # doors: no diagonal moves through doors
            if (r[y][x] in "+" or ch == "+" or (game.obs.cell(x, y).color in ("yellow", "brown") and r[y][x] in WALLS)
                or (ch in WALLS)) and dx and dy:
                continue
            dist[(nx, ny)] = (x, y)
            q.append((nx, ny))
    return dist, order, r


def frontier(game: Game, visited, bad):
    dist, order, r = bfs(game, bad)
    for (x, y) in order:
        if (x, y) in visited or (x, y) in bad:
            continue
        for dx, dy in DIRS.values():
            nx, ny = x + dx, y + dy
            if 0 <= nx < 80 and 0 <= ny < 21 and r[ny][nx] == " ":
                return (x, y), dist
    return None, dist


def path_first_step(dist, hero, target):
    p = target
    while dist[p] is not None and dist[p] != hero:
        p = dist[p]
    if dist[p] is None:
        return None
    return p


def step_dir(hero, nxt):
    d = (nxt[0] - hero[0], nxt[1] - hero[1])
    for k, v in DIRS.items():
        if v == d:
            return k
    return None


def monsters(game: Game):
    """adjacent/visible monster letters (not pets/statues)."""
    r = rows(game)
    out = []
    hx, hy = game.obs.hero
    for y in range(21):
        for x in range(80):
            c = r[y][x]
            if (c.isalpha() or c in "&@';:") and c != "I" and (x, y) != (hx, hy):
                f = game.obs.fact(x, y)
                if Fact.PET in f or Fact.STATUE in f:
                    continue
                out.append((x, y, c))
    return out
