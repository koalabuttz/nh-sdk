"""Print cells listed in CELLS env 'x,y;x,y'."""
import os
from nhsdk import Game


def main(game: Game) -> None:
    for p in os.environ.get("CELLS", "").split(";"):
        x, y = map(int, p.split(","))
        print(x, y, game.obs.cell(x, y))
