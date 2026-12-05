from nhsdk import Game
from op1lib import Bot


def main(game: Game) -> None:
    b = Bot(game)
    gold = b.find_char("$")
    print("me", b.me(), "gold", gold)
    if gold:
        x, y = gold[0]
        print("arrived", b.travel(x, y), b.me(), "turn", b.turn())
        b.do(",")
    print(game.screen())
