"""hk2: look at inventory and map. Run with: nhsdk run hk2 bots/hk2/look.py"""

from nhsdk import Game, KeyNeed


def main(game: Game) -> None:
    print(game.screen())
    game.press("i")
    print("INV:", game.text())
    game.cancel()
    print(game.obs.cursor if hasattr(game.obs, "cursor") else "")
    print("at:", game.obs.find("@"), "need:", game.need)
