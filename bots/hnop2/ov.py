from nhsdk import Game
from bot import Bot


def main(game: Game) -> None:
    b = Bot(game)
    print(repr(b.overview()))
    print(b.st["levels"]["3"].get("mines_down"), b.st["levels"]["3"].get("down"))
