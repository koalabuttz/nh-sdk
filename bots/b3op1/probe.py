from nhsdk import Game, settle


def main(game: Game) -> None:
    o = game.obs
    print(o.hero)
    for y in range(21):
        for x in range(80):
            c = o.cell(x, y)
            if c.char != " ":
                print((x, y, c.char, c.color, c.style), end=" ")
    print()
    game.press("i")
    print(game.need)
    print(game.text() if hasattr(game, "text") else "")
    for r in game.menu_rows():
        print(r)
    game.cancel()
    settle(game)
    print(game.screen())
