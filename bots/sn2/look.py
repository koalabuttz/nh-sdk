from nhsdk import Game
from lib import *


def main(game: Game) -> None:
    show(game)
    print(hero(game), monsters(game, "f"))
