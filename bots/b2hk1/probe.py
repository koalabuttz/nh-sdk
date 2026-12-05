import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nhsdk import Game
from lib import travel, me, settle, adjacent_monsters, cell

def main(game: Game) -> None:
    print("adj", adjacent_monsters(game))
    print("cell(8,11)", repr(cell(game, 8, 11)), "cell(8,12)", repr(cell(game, 8, 12)), "cell(7,12)", repr(cell(game, 7, 12)))
    travel(game, 8, 11)
    print("me after travel", me(game), [m.text for m in game.obs.messages])
    print(game.screen()[:600])
