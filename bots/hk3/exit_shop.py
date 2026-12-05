"""hk3 one-off: step east out of the shop door. Run: nhsdk run hk3 bots/hk3/exit_shop.py"""

from nhsdk import Game

from lib import hero, settle, step_to


def main(game: Game) -> None:
    settle(game)
    for _ in range(2):
        pos = hero(game)
        print("at", pos, "stepping east")
        step_to(game, (pos[0] + 1, pos[1]), pos)
    print("now", hero(game))
