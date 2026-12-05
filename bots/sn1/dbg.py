from nhsdk import Game
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent))
import lib
from lib import *


def main(game: Game) -> None:
    lib.CUR[0] = dlvl(game)
    print("hero", hero(game))
    for x, y in game.obs.find("F"):
        print("F", x, y, game.obs.cell(x, y))
    f = bfs(game, frontier)
    print("frontier", f)
