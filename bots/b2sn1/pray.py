from nhsdk import Game, YnNeed, AckNeed
def main(game: Game) -> None:
    game.press("#")
    print(game.need)
    game.type("pray")
    print(game.need)
    if isinstance(game.need, YnNeed): game.press("y")
    for _ in range(8):
        if isinstance(game.need, AckNeed):
            print(game.text()); game.ack()
    print(game.screen())
