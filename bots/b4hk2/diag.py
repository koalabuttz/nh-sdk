"""Diagnostic: the map around the known corridors, with x indexes, and the frontier."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from kit import dead_ends, frontier  # noqa: E402
from nhsdk import Game  # noqa: E402


def main(game: Game) -> None:
    rows = game.obs.rows()
    print("hero", game.obs.hero, "x:", "".join(str(x % 10) for x in range(60, 80)))
    for y in range(2, 18):
        print("%2d %s" % (y, rows[y][60:80]))
    print("frontier", frontier(game, set())[:12])
    print("dead ends", dead_ends(game)[:12])
