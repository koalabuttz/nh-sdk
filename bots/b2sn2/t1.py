import sys
sys.path.insert(0, "/home/user/nh-sdk/bots/sn2")
from nhsdk import Game
import lib

def main(game: Game) -> None:
    print(lib.hero(game), lib.hp(game))
    game.press("i")
    print(game.text())
    game.cancel()
    print(game.screen())
