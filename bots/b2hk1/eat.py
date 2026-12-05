"""Eat a food ration (inventory letter found by name). Prints what happens."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nhsdk import Game, YnNeed, MenuNeed
from lib import settle


def main(game: Game) -> None:
    game.press("i")
    print(game.text() if game.need is not None and not isinstance(game.need, YnNeed) else "")
    game.cancel()
    settle(game)
    game.press("e")
    n = game.need
    print("eat prompt:", n)
    if isinstance(n, YnNeed):
        print("choices", getattr(n, "choices", None), getattr(n, "prompt", None))
        game.press("d")
    elif isinstance(n, MenuNeed):
        rows = game.menu_rows()
        print(game.text())
    settle(game, 10)
    print("status:", game.obs.status_text("hunger"), [m.text for m in game.obs.messages])
