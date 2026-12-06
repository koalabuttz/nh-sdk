from nhsdk import Game, GameOver, settle, YnNeed
def main(game: Game) -> None:
    try:
        for _ in range(20):
            if game.need is None: break
            if isinstance(game.need, YnNeed):
                game.press("n")
            else:
                game.ack()
    except GameOver:
        pass
    print(game.ending)
