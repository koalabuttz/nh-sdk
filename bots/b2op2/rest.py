"""Wield W (env) if given, then rest (m-prefixed search) until HP >= FRAC of max."""
import os
from nhsdk import Game, KeyNeed
import lib


def main(game: Game) -> None:
    st = lib.S()
    g = game
    lib.settle(g, st)
    w = os.environ.get("W", "")
    if w:
        lib.cmd(g, st, "w" + w)
    frac = float(os.environ.get("FRAC", "0.8"))
    t0 = lib.turn(g)
    for _ in range(400):
        h, hm = lib.hp(g)
        if h >= hm * frac:
            break
        if not isinstance(g.need, KeyNeed):
            lib.settle(g, st)
        lib.cmd(g, st, "20s")
        if lib.turn(g) == t0:
            lib.cmd(g, st, "ms")
        t0 = lib.turn(g)
    st.save()
    print(g.screen())
