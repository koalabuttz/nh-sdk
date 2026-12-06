from nhsdk import Game, YnNeed, AckNeed
def main(game: Game) -> None:
    for _ in range(20):
        n = game.need
        if n is None:
            break
        if isinstance(n, YnNeed):
            game.press("n")
        elif isinstance(n, AckNeed):
            game.ack()
        else:
            game.cancel()
    print(game.ending)
