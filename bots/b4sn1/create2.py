from nhsdk import Game, settle


def main(game: Game) -> None:
    for r in game.menu_rows():
        print(r)
    print(game.text())
