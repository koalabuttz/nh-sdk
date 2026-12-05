import sys
sys.path.insert(0, "bots/b3sn1")
from nhsdk import Game, settle
from lib import *

def main(game: Game) -> None:
    d0 = game.obs.stats.depth
    for _ in range(6):
        res = explore(game, 90)
        print("explore:", res, "dlvl", game.obs.stats.depth, "hp", game.obs.stats.hp, "T", game.obs.stats.time)
        if res in ("lowhp", "prompt", "hungry"): break
        if res == "seen>":
            tgt = None
            for y, row in enumerate(game.obs.rows()):
                if ">" in row: tgt = (row.index(">"), y)
            assert tgt is not None
            w = walk_to(game, tgt[0], tgt[1], 120)
            print(w)
            if w == "nopath":
                print(explore(game, 40, False))
                continue
            if hero(game) == tgt:
                game.press(">")
                if not game.at_command: settle(game)
                print("descended ->", game.obs.stats.depth)
                break
        elif res in ("nofrontier", "stuck"):
            de = deadends(game)
            h = hero(game)
            de.sort(key=lambda p: abs(p[0]-h[0]) + abs(p[1]-h[1]))
            print("deadends", de)
            for (x, y) in de[:4]:
                walk_to(game, x, y, 100)
                game.count("s", 20)
            if not de:
                game.count("s", 15)
    print(game.screen())
