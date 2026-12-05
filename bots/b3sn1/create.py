from nhsdk import Game, settle

def main(game: Game) -> None:
    game.select("Yes; start game")
    print(game.screen())
    if game.need.__class__.__name__ == "AckNeed":
        game.ack()
    print([r.text for r in game.menu_rows()])
    game.select("No, just start play")
    r = settle(game)
    print(r)
    print(game.screen())
