import sys
sys.path.insert(0, "/home/user/nh-sdk/bots/hk4")
from nhsdk import Game
from lib import where


def main(game: Game) -> None:
    game.press("i")
    print(where(game))
    print(game.text())
    game.cancel()
    print(where(game))
