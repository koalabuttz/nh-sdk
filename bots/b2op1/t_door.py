from nhsdk import Game
from op1lib import Player


def main(game: Game) -> None:
    p = Player(game, verbose=True)
    p.lvl()["bad"] = []
    tx, ty = 34, 4
    for _ in range(80):
        if p.me() == (tx, ty):
            break
        path = p.bfs(lambda a, b: (a, b) == (tx, ty))
        if not path:
            print("no path")
            break
        p.step(*path[0])
    print("at", p.me())
    p.step(33, 4)
    print("after", p.me(), p.recent(5))
    p.persist()
