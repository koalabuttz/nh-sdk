"""Show #overview text."""
from nhsdk import Game, LineNeed
import lib


def main(game: Game) -> None:
    st = lib.S()
    lib.settle(game, st)
    print(lib.overview(game, st))
