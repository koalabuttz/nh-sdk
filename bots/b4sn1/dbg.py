from nhsdk import Game, settle
def main(game: Game) -> None:
    game.press("#")
    game.type("overview")
    print(game.text())
    settle(game)
