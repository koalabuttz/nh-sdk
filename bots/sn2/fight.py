from nhsdk import Game
from lib import *


def main(game: Game) -> None:
    for _ in range(6):
        if not fight_adjacent(game, "f"):
            break
        print(hp(game), [m for m in monsters(game, "f") if abs(m[0]-hero(game)[0])<3 and abs(m[1]-hero(game)[1])<3])
    show(game)
