from nhsdk import Game, MenuNeed, AckNeed


def main(game: Game) -> None:
    game.press("i")
    print(game.text())
    game.cancel() if isinstance(game.need, MenuNeed) else game.ack()
    print(game.screen())
