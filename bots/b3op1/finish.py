"""Answer the end-of-game questions with n and print the ending."""
from nhsdk import Game, YnNeed, settle


def main(game: Game) -> None:
    print("\n".join(m.text for m in game.log.last(25)))
    for _ in range(20):
        if game.closed:
            break
        if isinstance(game.need, YnNeed):
            game.press("n")
        else:
            settle(game)
            if game.at_command:
                break
    print(game.ending)
