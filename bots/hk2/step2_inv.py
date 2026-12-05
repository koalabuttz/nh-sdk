"""Step 2: look at the inventory, then close it."""

from nhsdk import AckNeed, Game, KeyNeed, MenuNeed


def main(game: Game) -> None:
    if not isinstance(game.need, KeyNeed):
        print("not at command prompt:", game.need)
        return
    game.press("i")
    need = game.need
    print("after i:", need)
    print(game.text() if need is not None and not isinstance(need, KeyNeed) else "")
    game.cancel()
    print(game.screen())
