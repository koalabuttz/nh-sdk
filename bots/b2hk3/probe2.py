"""hk3 probe: why does frontier travel not progress in corridors?"""

from nhsdk import Game
from lib import frontier, hero, resolve, travel


def main(game: Game) -> None:
    resolve(game)
    for _ in range(4):
        f = frontier(game)
        print("hero", hero(game), "frontier", f)
        if f is None:
            break
        moved = travel(game, f[0], f[1])
        print("moved", moved, "msgs", [m.text for m in game.obs.messages], "need", game.need)
        resolve(game)
    print("\n".join(game.obs.rows()[0:14]))
