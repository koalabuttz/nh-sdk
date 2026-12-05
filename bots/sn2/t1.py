from nhsdk import Game
from lib import *


def main(game: Game) -> None:
    print(game.need)
    print(game.text())
    game.select([])
    print(game.need)
    print(game.obs.messages)
