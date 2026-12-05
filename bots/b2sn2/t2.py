from nhsdk import Game
def main(game: Game) -> None:
    game.press("i")
    print(game.text())
    game.cancel()
    game.press("e")
    print(game.need, game.screen()[:200])
    game.cancel()
