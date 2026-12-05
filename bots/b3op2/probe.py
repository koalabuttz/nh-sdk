from nhsdk import Game, look
from lib import capture, inventory, monsters


def main(game: Game) -> None:
    for (x, y, ch) in monsters(game):
        print(x, y, ch, game.obs.cell(x, y), look(game, x, y).text)
    print(inventory(game))
    print(game.obs.conditions)
    print([m.text for m in game.log.last(10)])
