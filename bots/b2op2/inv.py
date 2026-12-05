"""Print inventory (i), then escape."""
from nhsdk import Game, MenuNeed
import lib


def main(game: Game) -> None:
    st = lib.S()
    lib.settle(game, st)
    game.press("i")
    if isinstance(game.need, MenuNeed):
        print(game.text())
        game.cancel()
    lib.settle(game, st)
    print(game.screen())
    st.save()
