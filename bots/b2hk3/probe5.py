"""hk3 probe: which keys pass game time right now?"""

from nhsdk import Game
from lib import resolve, turn, hero


def main(game: Game) -> None:
    resolve(game)
    print("start turn", turn(game), "hero", hero(game))
    for k in [".", "s", "h", "l", "j", "k", "y", "u", "b", "n", "s"]:
        t0 = turn(game)
        o = game.press(k)
        print(repr(k), "turn", t0, "->", turn(game), "hero", hero(game), "msgs", [m.text for m in o.messages][-2:])
    print("\n".join(game.obs.rows()[2:7]))
