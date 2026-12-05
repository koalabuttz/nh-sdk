from nhsdk import Game
from lib import *


def main(game: Game) -> None:
    game.press("#")
    print(kind(game))
    game.type("pray")
    print(game.screen()[-200:])
    game.press("y")
    for _ in range(8):
        if kind(game) == "ack":
            print(game.text())
            game.ack()
    show(game)
