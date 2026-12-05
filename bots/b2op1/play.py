import sys
from nhsdk import Game
from op1lib import Player

MAX_ACTIONS = 2500
MAX_DLVL = 99


def main(game: Game) -> None:
    p = Player(game, verbose=True)
    try:
        r = p.play(MAX_ACTIONS, MAX_DLVL)
    finally:
        p.persist()
    print("COUNTS", p.counts)
    print("RESULT:", r, "turn", p.turn() if not game.closed else "-", "dlvl", p.dlvl())
    print(game.screen())
