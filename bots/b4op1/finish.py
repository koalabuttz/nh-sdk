"""Answer the end-of-game questions with n and show the tombstone."""
from nhsdk import AckNeed, Game, MenuNeed, YnNeed


def main(game: Game) -> None:
    for _ in range(40):
        need = game.need
        if need is None:
            break
        if isinstance(need, YnNeed):
            game.press("n")
        elif isinstance(need, AckNeed):
            print(game.text())
            game.ack()
        elif isinstance(need, MenuNeed):
            game.select([])
        else:
            print(game.screen())
            break
    print("ENDING:", game.ending)
