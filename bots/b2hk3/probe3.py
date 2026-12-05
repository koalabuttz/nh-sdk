"""hk3 probe: colours of wall, door and corridor glyphs."""

from collections import Counter
from nhsdk import Game
from lib import resolve


def main(game: Game) -> None:
    resolve(game)
    c: Counter[tuple[str, str]] = Counter()
    for y, row in enumerate(game.obs.cells):
        for x, cell in enumerate(row):
            if cell.char in "|-+#.F":
                c[(cell.char, cell.color)] += 1
    for k, v in sorted(c.items()):
        print(k, v)
