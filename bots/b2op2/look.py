"""Farlook a square: LC=char or LX/LY."""
import os
from nhsdk import Game
import lib


def main(game: Game) -> None:
    st = lib.S()
    lib.settle(game, st)
    ch = os.environ.get("LC", "")
    x, y = game.obs.find(ch)[0] if ch else (int(os.environ["LX"]), int(os.environ["LY"]))
    print("LOOK:", lib.farlook(game, st, x, y))
    print("need", game.need)
    st.save()
