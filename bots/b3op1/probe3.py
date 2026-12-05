from nhsdk import Game
from lib import Agent


def main(game: Game) -> None:
    a = Agent(game)
    a.new_level_check()
    a.scan()
    h = a.hero()
    assert h
    d, _ = a.dijkstra(h)
    fr = a.frontier()
    print("hero", h, "frontier", fr[:20])
    print("reach", [p for p in fr if p in d])
    for p in [(7, 5), (8, 5), (10, 5), (11, 6), (12, 6), (13, 9), (25, 9), (25, 10), (34, 8), (30, 8)]:
        c = game.obs.cell(*p)
        print(p, repr(c.char), c.color, p in d, p in a.visited, a.passable(*p))
