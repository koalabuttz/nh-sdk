from nhsdk import Game, YnNeed
def main(game: Game) -> None:
    for _ in range(8):
        if game.need is None:
            break
        if isinstance(game.need, YnNeed):
            game.press("n")
        else:
            print(game.text()); game.ack()
    print(game.ending)
    print(game.log.last(40))
