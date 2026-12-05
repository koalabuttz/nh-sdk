"""hk3 probe: print the exploration path and what a step does."""

from nhsdk import Game
from lib import DIRS, frontier_path, hero, resolve


def main(game: Game) -> None:
    resolve(game)
    p = frontier_path(game)
    print("hero", hero(game), "path", p[:6] if p else p)
    if p:
        h = hero(game)
        print("first step delta", (p[0][0] - h[0], p[0][1] - h[1]))
        for y in range(3, 8):
            print(y, repr("".join(c.char + ("b" if c.color == "brown" else "") for c in game.obs.cells[y][62:70])))
    print("need", game.need, "msgs", [m.text for m in game.obs.messages])
