from nhsdk import Game, look, here, settle


def main(game: Game) -> None:
    h = game.obs.hero
    print("hero", h)
    assert h is not None
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            c = game.obs.cell(h[0] + dx, h[1] + dy)
            print(dx, dy, repr(c.char), c.color, game.obs.fact(h[0] + dx, h[1] + dy))
    print(look(game, h[0] - 1, h[1]).text)
    print(here(game).text)
    for k in "lkjh":
        game.press(k)
        settle(game)
        print(k, game.last)
