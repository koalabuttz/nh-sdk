from nhsdk import Game
from op1lib import Player


def main(game: Game) -> None:
    p = Player(game, verbose=True)
    mx, my = p.me()
    p.step(mx + 1, my)
    p.loot_here()
    p.act_key("i")
    print(game.text() if game.need and game.need.kind in ("menu", "ack") else "")
    p.settle()
