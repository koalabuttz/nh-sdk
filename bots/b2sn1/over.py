from nhsdk import Game, YnNeed, AckNeed, GameOver
def main(game: Game) -> None:
    for _ in range(15):
        try:
            n = game.need
            if isinstance(n, YnNeed): game.press("n")
            elif isinstance(n, AckNeed): print(game.text()[:300]); game.ack()
            else: game.cancel()
        except GameOver:
            print("over"); return
