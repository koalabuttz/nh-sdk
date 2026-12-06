"""dvhk1: answer the end-of-game questions with n until the episode closes."""

from nhsdk import AckNeed, Game, YnNeed


def main(game: Game) -> None:
    for _ in range(40):
        need = game.need
        if need is None:
            break
        if isinstance(need, YnNeed):
            game.press("n")
        elif isinstance(need, AckNeed):
            game.ack()
        else:
            game.cancel()
    print("ending:", game.ending)
