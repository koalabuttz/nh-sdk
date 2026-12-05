from nhsdk import Game
from lib import *


def main(game: Game) -> None:
    game.press("z")
    game.press("c")
    game.press("l")
    clear(game)
    print(hp(game))
    show(game)
