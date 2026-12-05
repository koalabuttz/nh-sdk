from nhsdk import Game, look
from lib import clear


def main(game: Game) -> None:
    g = game
    for p in g.obs.find("^"):
        print(p, look(g, *p).text.splitlines()[-1])
    for p in [(54, 14), (55, 15), (54, 15), (55, 14)]:
        c = g.obs.cell(*p)
        print(p, repr(c.char), c.color, look(g, *p).text.splitlines()[-1])
