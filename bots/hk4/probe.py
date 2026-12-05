from nhsdk import Game


def main(game: Game) -> None:
    print(game.screen())
    game.press(";")
    print(game.need)
    game.cancel()
    game.press(":")
    print("LOOK:", [m.text for m in game.obs.messages])
    game.cancel()
    print(game.screen())
