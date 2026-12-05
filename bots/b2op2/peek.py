"""Print screen plus cell styles of non-floor things."""
from nhsdk import Game


def main(game: Game) -> None:
    o = game.obs
    print(game.screen())
    print("cursor", o.cursor)
    for y, row in enumerate(o.cells):
        for x, c in enumerate(row):
            if c.char not in " .-|#":
                print(x, y, repr(c.char), c.color, c.style, c.frame)
    print([w for w in o.windows])
