"""b3hk3: answer the death questions after a hero dies, so the episode closes."""

from nhsdk import AckNeed, Game, GameOver, YnNeed


def main(game: Game) -> None:
    for _ in range(40):
        need = game.need
        if need is None:
            break
        try:
            if isinstance(need, YnNeed):
                game.press("n")
            elif isinstance(need, AckNeed):
                game.ack()
            else:
                game.cancel()
        except GameOver:
            break
    print("ending:", game.ending)
