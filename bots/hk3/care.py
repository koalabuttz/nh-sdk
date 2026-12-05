"""hk3 task: show the inventory, and pray if Weak from hunger (major trouble).

Run: nhsdk run hk3 bots/hk3/care.py
"""

from nhsdk import Game, AckNeed, MenuNeed

from lib import hunger, pray, settle, turn


def main(game: Game) -> None:
    settle(game)
    print("hunger:", repr(game.obs.status_text("hunger")), "turn", turn(game))
    if hunger(game) in ("Weak", "Fainting", "Fainted"):
        print("praying to fix hunger")
        pray(game)
        print("after prayer: hunger", repr(hunger(game)), "turn", turn(game))
        for m in game.obs.messages:
            print("  msg:", m.text)
