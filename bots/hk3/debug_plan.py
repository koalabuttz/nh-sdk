"""hk3 debug: why does the planner see no frontier? Read-only."""

from collections import deque

from nhsdk import Game

from lib import DIRS, cell_at, hero, in_map, is_door, settle, walkable, is_monster


def main(game: Game) -> None:
    settle(game)
    start = hero(game)
    rows = game.obs.rows()
    seen = {start}
    q = deque([start])
    while q:
        cur = q.popleft()
        cc = cell_at(game, cur)
        for dx, dy in DIRS.values():
            nxt = (cur[0] + dx, cur[1] + dy)
            if not in_map(*nxt) or nxt in seen:
                continue
            nc = cell_at(game, nxt)
            if not walkable(nc):
                continue
            if dx and dy and (is_door(cc) or is_door(nc)):
                continue
            seen.add(nxt)
            q.append(nxt)
    print("hero", start, "reachable", len(seen))
    for y, r in enumerate(rows):
        if r.strip():
            print("%2d|%s|" % (y, r))
    cands = []
    for (x, y) in seen:
        for dx, dy in DIRS.values():
            if in_map(x + dx, y + dy) and cell_at(game, (x + dx, y + dy)).char == " ":
                cands.append((x, y, cell_at(game, (x, y)).char))
                break
    print("reachable squares next to unknown:", sorted(set(cands))[:40])
    for y in range(0, 8):
        print("cells row", y, [(x, cell_at(game, (x, y)).char, cell_at(game, (x, y)).color) for x in range(44, 58) if cell_at(game, (x, y)).char not in " "][:20])
