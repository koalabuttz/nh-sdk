"""hk2: debug travel. Run with: nhsdk run hk2 bots/hk2/t2.py"""

from nhsdk import Game, PositionNeed


def main(game: Game) -> None:
    game.press("_")
    print("after _ need:", game.need)
    print("prompt-ish msgs:", [m.text for m in game.obs.messages])
    if isinstance(game.need, PositionNeed):
        game.position(18, 14)
        print("after position need:", game.need, [m.text for m in game.obs.messages])
    print("cursor", game.obs.cursor, "turn", game.obs.status_text("time"))
