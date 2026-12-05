"""Walk to GX,GY by BFS steps, then pick up food/daggers there."""
import os
from nhsdk import Game
import lib


def main(game: Game) -> None:
    st = lib.S()
    g = game
    lib.settle(g, st)
    goal = (int(os.environ["GX"]), int(os.environ["GY"]))
    for _ in range(80):
        pos = lib.hero(g)
        if pos == goal:
            break
        p = lib.bfs(g, pos, lambda x, y: (x, y) == goal, set())
        if p is None:
            print("no path")
            break
        lib.step(g, st, (p[0][0] - pos[0], p[0][1] - pos[1]))
    if lib.hero(g) == goal:
        lib.pickup_food(g, st)
    st.save()
    print(g.screen())
