from nhsdk import Game
from lib import *


def main(game: Game) -> None:
    for _ in range(12):
        h, hm = hp(game)
        if h * 10 >= hm * 8:
            break
        hx, hy = hero(game)
        if any(abs(x - hx) <= 3 and abs(y - hy) <= 3 for x, y, c in monsters(game, "f")):
            print("monster near")
            break
        game.keys("20s")
    print(hp(game), game.obs.status_text("time"), game.obs.status_text("hunger"))
