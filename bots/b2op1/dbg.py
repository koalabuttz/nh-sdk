from nhsdk import Game
from op1lib import Player


def main(game: Game) -> None:
    p = Player(game, verbose=True)
    st = p.down_stairs()
    print("me", p.me(), "down", st)
    if st:
        path = p.bfs(lambda a, b: (a, b) == st[0])
        print("path", path)
        if path:
            x, y = path[0]
            print("first", p.g.obs.cell(x, y), p.is_door(x, y))
            p.step(x, y)
            print("after", p.me(), p.recent(3))
