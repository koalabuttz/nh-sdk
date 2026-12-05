"""hk3 one-off: wait ten turns (searching) so a shopkeeper can step aside. Run: nhsdk run hk3 bots/hk3/wait.py"""

from nhsdk import Game

from lib import hero, settle, turn


def main(game: Game) -> None:
    settle(game)
    game.keys("s" * 10)
    settle(game)
    print("waited; turn", turn(game), "hero", hero(game))
