from nhsdk import Game


def main(game: Game) -> None:
    o = game.obs
    for y in range(15, 20):
        print(y, [(x, o.cell(x, y).char, o.cell(x, y).color) for x in range(3, 18) if o.cell(x, y).char != " "])
