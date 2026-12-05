from nhsdk import Game
from op1lib import Player


def main(game: Game) -> None:
    p = Player(game, verbose=False)
    mx, my = p.me()
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            print((mx + dx, my + dy), p.g.obs.cell(mx + dx, my + dy))
