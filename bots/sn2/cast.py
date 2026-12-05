from nhsdk import Game
from lib import *


def main(game: Game) -> None:
    game.press("Z")
    if kind(game) == "menu":
        pick(game, "a")
    game.press("l")
    clear(game)
    print(hp(game), monsters(game, "f"))
    show(game)
