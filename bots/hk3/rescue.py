"""hk3 one-off: walk a fixed key sequence out of a trapped room (bear trap under an item).

Run: nhsdk run hk3 bots/hk3/rescue.py
"""

from nhsdk import Game

from lib import hero, settle, step_to, hp

KEYS = "uk"  # northeast into the pet's square, then north
STEPS_NORTH = 6


def main(game: Game) -> None:
    settle(game)
    print("start", hero(game), "hp", hp(game))
    for key in "u" + "k" * STEPS_NORTH:
        pos = hero(game)
        dirs = {"u": (1, -1), "k": (0, -1)}
        d = dirs[key]
        nxt = (pos[0] + d[0], pos[1] + d[1])
        new = step_to(game, nxt, pos)
        print("  ", key, pos, "->", new, "hp", hp(game))
    print("end", hero(game), "hp", hp(game))
