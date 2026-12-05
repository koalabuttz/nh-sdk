"""hk3 one-off: walk to a chosen square and search there. Run: nhsdk run hk3 bots/hk3/goto_search.py"""

from nhsdk import Game

from lib import hero, hp, plan, settle, step_to

TARGET = (45, 13)
SEARCH_TURNS = 20


def main(game: Game) -> None:
    settle(game)
    for _ in range(200):
        pos = hero(game)
        if pos == TARGET:
            break
        path = plan(game, pos, set(), set(), False, None, frozenset({TARGET}))
        if not path:
            print("no path from", pos, "to", TARGET)
            return
        step_to(game, path[0], pos)
    print("at", hero(game), "hp", hp(game))
    game.keys("s" * SEARCH_TURNS)
    settle(game)
    print("searched; now at", hero(game))
