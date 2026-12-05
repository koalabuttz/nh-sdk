from nhsdk import Game
from lib import show


def main(game: Game) -> None:
    game.press("i")
    show(game)
    game.cancel() if game.need and game.need.kind != "command" else None
