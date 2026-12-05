"""Step 1 of character creation: answer n, look at the role menu."""

from nhsdk import Game, MenuNeed, YnNeed, AckNeed


def main(game: Game) -> None:
    if isinstance(game.need, YnNeed):
        game.press("n")
    print(game.screen())
    need = game.need
    if isinstance(need, MenuNeed):
        print(game.text())
