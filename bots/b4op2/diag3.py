from nhsdk import Game, look, settle


def main(game: Game) -> None:
    h = game.obs.hero
    assert h is not None
    print("hero", h)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            x, y = h[0] + dx, h[1] + dy
            c = game.obs.cell(x, y)
            t = look(game, x, y).text if c.char not in " #.@" else ""
            print(dx, dy, repr(c.char), c.color, int(game.obs.fact(x, y)), t.replace("\n", " / "))
    game.press("i")
    print(game.text())
    game.cancel()
    settle(game)
