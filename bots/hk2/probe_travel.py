"""Probe: where the cursor and the hero are, and what the frontier search sees."""

from nhsdk import Game

from lib import frontier, hero_pos


def main(game: Game) -> None:
    o = game.obs
    print("cursor", o.cursor, "at-signs", o.find("@"), "hero_pos", hero_pos(o))
    print("frontier", frontier(o))
    for y in range(4, 11):
        print(y, repr(o.rows()[y][14:32]))
