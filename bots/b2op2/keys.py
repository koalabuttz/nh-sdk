"""Press keys given in KEYS env var, settle, print screen."""
import os
from nhsdk import Game
import lib


def main(game: Game) -> None:
    st = lib.S()
    for k in os.environ.get("KEYS", ""):
        lib.settle(game, st)
        if game.need is None:
            break
        game.press(k)
        print("need after", repr(k), game.need)
    lib.settle(game, st)
    st.save()
    print(game.screen())
