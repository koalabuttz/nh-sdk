import sys
sys.path.insert(0, "bots/b3sn1")
from nhsdk import Game
from lib import *

def main(game: Game) -> None:
    print(explore(game, 80))
    print(game.screen())
