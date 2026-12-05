from nhsdk import Game, settle
def main(game: Game) -> None:
    for i in range(12):
        if game.need.__class__.__name__ == "YnNeed": game.press("n")
        else: game.ack()
    print(game.ending)
