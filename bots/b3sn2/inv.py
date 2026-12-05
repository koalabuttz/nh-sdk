from nhsdk import Game, settle
def main(game: Game) -> None:
    game.press("i"); print(game.text()); settle(game)
    print(game.screen())
