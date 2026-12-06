from nhsdk import Game, settle


def main(game: Game) -> None:
    game.select("Yes; start game")
    for i in range(6):
        print(game.need)
        if game.menu_rows():
            try:
                game.select("No, just start play")
            except Exception as e:
                print("ERR", e)
                game.ack() if False else None
        else:
            r = settle(game)
            print(r)
    print(game.screen())
