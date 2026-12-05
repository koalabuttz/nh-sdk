"""Debug frontier planning."""
from nhsdk import Game
import lib


def main(game: Game) -> None:
    st = lib.S()
    g = game
    pos = lib.hero(g)
    lv = st.level(lib.dlvl(g))
    visited = {tuple(v) for v in lv["visited"]}
    rows = lib.grid(g)
    fr = []
    for y in range(21):
        for x in range(1, 80):
            if (x, y) not in visited and lib.passable(g, x, y) and any(rows[ny][nx] == " " for nx, ny in lib.neighbors(x, y)):
                fr.append((x, y, rows[y][x]))
    print("pos", pos, "frontier", fr[:40])
    for (dx, dy) in lib.DIRS:
        x, y = pos[0]+dx, pos[1]+dy
        c = g.obs.cell(x, y)
        print(dx, dy, repr(c.char), c.color, lib.passable(g, x, y))
    p = lib.bfs(g, pos, lambda x, y: (x, y) in {(f[0], f[1]) for f in fr}, set())
    print("path", p)
    if p:
        d = (p[0][0]-pos[0], p[0][1]-pos[1])
        print(lib.step(g, st, d), lib.hero(g))
