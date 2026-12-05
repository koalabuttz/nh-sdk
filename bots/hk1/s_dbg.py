from nhsdk import Game, MenuNeed


def main(game: Game) -> None:
    need = game.need
    print(need)
    for r in game.menu_rows():
        print(r.r, repr(r.text), r.selectable, r.key, r.group, r.initial)
