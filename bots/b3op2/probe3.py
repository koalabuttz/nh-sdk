from nhsdk import Game, travel
from lib import clear, new_msgs


def main(game: Game) -> None:
    g = game
    for i in range(3):
        cur = g.log.cursor
        g.count("s", 10)
        clear(g)
        print(new_msgs(g, cur))
        cur = g.log.cursor
        g.press("h")
        clear(g)
        print("h", g.obs.hero, new_msgs(g, cur))
        if g.obs.hero != (54, 15):
            break
    print(g.screen())
