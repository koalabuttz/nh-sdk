from nhsdk import Game
from lib import DIRS, clear, monsters, new_msgs


def main(game: Game) -> None:
    g = game
    clear(g)
    for i in range(20):
        h = g.obs.hero
        assert h is not None
        east = [m for m in monsters(g) if m[1] == h[1] and m[0] == h[0] + 1 and m[2] == "e"]
        if not east:
            print("east eye gone")
            break
        cur = g.log.cursor
        t0 = g.obs.stats.time
        g.press("F")
        g.press("l")
        clear(g)
        print(t0, g.obs.stats.time, g.obs.stats.hp, new_msgs(g, cur))
        if (g.obs.stats.hp or 0) < 15:
            break
    print(g.screen())
