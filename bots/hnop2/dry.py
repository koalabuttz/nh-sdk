"""Dry analysis: compute the bot's decisions without acting."""
from nhsdk import Game
from bot import Bot


def main(game: Game) -> None:
    b = Bot(game)
    o = game.obs
    h = o.hero
    assert h is not None
    lv = b.lvl()
    print("hero", h, "down", lv.get("down"), "up", lv.get("up"))
    for y in range(5, 9):
        for x in range(4, 11):
            c = o.cell(x, y)
            print((x, y), repr(c.char), c.color, b.passable(x, y), end="; ")
        print()
    visited = {(v[0], v[1]) for v in lv["visited"]}
    for start in [h, (6, 7)]:
        dist, prev = b.dijkstra(start)
        best = None
        for p, d in dist.items():
            if p == start or p in visited:
                continue
            if any(o.cell(*q).char == " " for q in b.neighbors(*p)):
                if best is None or d < best[0]:
                    best = (d, p)
        print("from", start, "best", best, "step", best and b.first_step(prev, start, best[1]))
