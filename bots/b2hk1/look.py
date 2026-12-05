"""Print the full map with coordinates, the frontier list, and recent messages."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nhsdk import Game
from lib import frontier, me, settle


def main(game: Game) -> None:
    settle(game)
    rows = game.obs.rows()
    print("me", me(game), "need", game.need)
    print("    " + "".join(str(x // 10) for x in range(0, 40)))
    print("    " + "".join(str(x % 10) for x in range(0, 40)))
    for y, r in enumerate(rows[:14]):
        print("%2d  %s" % (y, r[:40]))
    print("frontier", frontier(game)[:20])
    print("msgs", [m.text for m in game.obs.messages])
