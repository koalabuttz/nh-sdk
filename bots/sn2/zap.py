from nhsdk import Game
from lib import *


def main(game: Game) -> None:
    game.press("z")
    game.press("c")
    print(game.screen()[-150:])
    game.press(".")
    clear(game)
    show(game)
