from nhsdk import Game


def main(game: Game) -> None:
    for y in range(10, 17):
        for x in range(14, 24):
            c = game.obs.cell(x, y)
            if c.char in "-|+":
                print((x, y), c.char, c.color)
