"""Throw item ITEM (default b) in direction DIR (hjklyubn) up to N times, picking it back up if it lands here."""
import os
from nhsdk import Game
import lib


def main(game: Game) -> None:
    st = lib.S()
    g = game
    lib.settle(g, st)
    k = os.environ.get("DIR", "h")
    d = [dd for dd, kk in lib.DIRS.items() if kk == k][0]
    for _ in range(int(os.environ.get("N", "5"))):
        if not lib.has_item(g, st, os.environ.get("ITEM", "b")):
            print("no more to throw")
            break
        out = lib.throw(g, st, os.environ.get("ITEM", "b"), d)
        if any("kill" in m or "destroy" in m for m in out):
            break
    st.save()
    print(g.screen())
