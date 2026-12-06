"""Farlook every monster-looking cell near the hero."""
from nhsdk import Game, look


def main(game: Game) -> None:
    h = game.obs.hero
    print("hero", h, game.obs.conditions)
    for ch in "CZ":
        for (x, y) in game.obs.find(ch):
            r = look(game, x, y)
            print(ch, (x, y), game.obs.fact(x, y), r.text.replace("\n", " | "))
