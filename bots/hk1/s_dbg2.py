"""Debug explore: print hero, path and outcome for a few steps."""

from typing import Set

from nhsdk import Game
from lib import Pos, bfs_path, frontier_goal, hero_pos, msgs, settle, turn, walk_path, adjacent_monsters, BLOCKED

VIS: Set[Pos] = set()


def main(game: Game) -> None:
    for i in range(6):
        settle(game)
        me = hero_pos(game)
        o = game.obs
        path = bfs_path(o, me, frontier_goal(o, VIS))
        print(i, "me", me, "turn", turn(game), "path", path, "adj", adjacent_monsters(game), "blocked", len(BLOCKED))
        VIS.add(me)
        if not path:
            break
        walk_path(game, path, 25)
        print("   now", hero_pos(game), "msgs", msgs(game)[:120])
