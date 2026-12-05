from nhsdk import Game, settle

def main(game: Game) -> None:
    print(game.screen())
    game.select("Yes; start game")
    print(game.screen()[-500:])
    if game.need.__class__.__name__ == "AckNeed":
        game.ack()
    print(game.screen()[-500:])
    game.select("No, just start play")
    settle(game)
    print(game.screen())
