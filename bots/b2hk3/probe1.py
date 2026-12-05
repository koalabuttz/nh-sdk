"""hk3 probe: check travel, inventory, and frontier helpers."""

from nhsdk import Game
from lib import dlvl, eat_food, frontier, hero, hp, inventory_letter, resolve, step_toward_stairs_or_explore, turn


def main(game: Game) -> None:
    resolve(game)
    print("hero", hero(game), "hp", hp(game), "dlvl", dlvl(game), "turn", turn(game))
    print("food letter:", inventory_letter(game, r"food ration"))
    print("frontier:", frontier(game))
    for _ in range(6):
        print(step_toward_stairs_or_explore(game), "hero", hero(game))
    print(game.screen())
