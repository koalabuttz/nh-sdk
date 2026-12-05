from nhsdk import Game, YnNeed, AckNeed
def main(game: Game) -> None:
    game.press("d")
    for _ in range(30):
        if isinstance(game.need, AckNeed): game.ack()
        else: break
    print(game.need, game.obs.status_text("hunger"), game.obs.status_text("time"))
