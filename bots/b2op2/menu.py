"""Print the current menu/ack contents and the need, without answering."""
from nhsdk import Game


def main(game: Game) -> None:
    print("need", game.need)
    print("windows", game.obs.windows)
    if game.need is not None and game.need.kind in ("menu", "ack"):
        for r in game.pages():
            print(r)
