from nhsdk import Game
import sys
sys.path.insert(0, "/home/user/nh-sdk/bots/sn2")
import lib
def main(game: Game) -> None:
    for y, r in enumerate(game.obs.rows()):
        for x, c in enumerate(r):
            if c.isalpha() or c == "@":
                print(x, y, c, game.obs.cell(x, y))
