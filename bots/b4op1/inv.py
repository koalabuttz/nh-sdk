from nhsdk import AckNeed, Game, MenuNeed, settle


def main(game: Game) -> None:
    settle(game)
    game.press("i")
    if isinstance(game.need, MenuNeed):
        for r in game.menu_rows():
            print(r.text)
    elif isinstance(game.need, AckNeed):
        print(game.text())
    game.cancel()
    settle(game)
    game.keys("^X")
    while isinstance(game.need, AckNeed):
        print(game.text())
        game.ack()
    settle(game)
    print(game.obs.conditions)
