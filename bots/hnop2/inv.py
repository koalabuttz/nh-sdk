from nhsdk import Game, MenuNeed, AckNeed


def main(game: Game) -> None:
    game.press("i")
    need = game.need
    if isinstance(need, MenuNeed):
        for r in game.menu_rows():
            print(r.selectable, r.key, r.text)
    elif isinstance(need, AckNeed):
        print(game.text())
    game.cancel()
    print(game.need)
