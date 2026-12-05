from nhsdk import Game
from op1lib import Player


def main(game: Game) -> None:
    p = Player(game, verbose=True)
    p.dive = 5
    p.level_budget = 250
    try:
        r = p.play(2500, 99)
    finally:
        if not game.closed:
            p.persist()
    print("COUNTS", p.counts)
    print("RESULT:", r, "dlvl", p.dlvl())
    print(game.screen())
