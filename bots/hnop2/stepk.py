from nhsdk import Game


def main(game: Game) -> None:
    for k in "kk":
        game.press(k)
        print(k, game.last)
        print(game.obs.hero, game.obs.cell(6, 6))
