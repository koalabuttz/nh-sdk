from nhsdk import Game
from op1lib import Player


def main(game: Game) -> None:
    p = Player(game, verbose=True)
    p.act_key("^O")
    print(game.need)
    if game.need and game.need.kind in ("menu", "ack"):
        print(game.text())
    p.settle()
    p.act_key("i")
    if game.need and game.need.kind in ("menu", "ack"):
        print(game.text())
    p.settle()
