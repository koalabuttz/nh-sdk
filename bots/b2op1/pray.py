from nhsdk import Game
from op1lib import Player


def main(game: Game) -> None:
    p = Player(game, verbose=True)
    p.pray()
    p.settle()
    print(game.screen()[-400:])
