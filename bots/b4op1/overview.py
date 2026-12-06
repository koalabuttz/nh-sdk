from nhsdk import AckNeed, Game, MenuNeed, settle


def main(game: Game) -> None:
    settle(game)
    game.press("#")
    game.type("overview")
    for _ in range(5):
        if isinstance(game.need, AckNeed):
            print("ACK:", game.text())
            game.ack()
        elif isinstance(game.need, MenuNeed):
            print("MENU:", [r.text for r in game.menu_rows()])
            game.select([])
        else:
            break
    print([m.text for m in game.log.last(5)])
