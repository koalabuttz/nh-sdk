"""b3hk1: probe attributes (gender) and inventory. No game time passes."""

from nhsdk import AckNeed, Game, MenuNeed, settle


def main(game: Game) -> None:
    m = game.mark()
    game.press("^X")
    for _ in range(5):
        if isinstance(game.need, AckNeed):
            print("XTEXT:", game.text()[:1500])
            game.ack()
        elif game.at_command:
            break
        else:
            print("need:", game.need)
            game.cancel()
    print("after ^X at_command:", game.at_command)
    m = game.mark()
    game.press("i")
    print("INV need:", type(game.need).__name__)
    if isinstance(game.need, MenuNeed):
        print([r.text for r in game.menu_rows()])
    else:
        print(game.screen())
    game.cancel()
    settle(game)
    print("back at command:", game.at_command)
