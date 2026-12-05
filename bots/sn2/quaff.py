from nhsdk import Game
from lib import *


def main(game: Game) -> None:
    game.press("q")
    print(game.screen()[-120:])
    game.press("g")
    clear(game)
    print(hp(game))
    for _ in range(4):
        if fight_adjacent(game, "f"):
            print(hp(game))
    show(game)
