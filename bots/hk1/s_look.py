"""Look at the map and inventory before playing."""

from nhsdk import Game
from lib import settle, hero_pos, status, dlvl, hp_pair


def main(game: Game) -> None:
    print(game.screen())
    print("hero", hero_pos(game), "dlvl", dlvl(game), "hp", hp_pair(game), "hunger", status(game, "hunger"))
    game.press("i")
    print(game.text())
    game.cancel()
    settle(game)
    print(game.screen())
