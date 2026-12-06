from nhsdk import Game, look


def main(game: Game) -> None:
    o = game.obs
    print("hero", o.hero, "pets", o.where(__import__("nhsdk").Fact.PET))
    rows = o.rows()
    for y in range(1, 21):
        print("%2d %s" % (y, rows[y]))
    h = o.hero
    assert h is not None
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            x, y = h[0] + dx, h[1] + dy
            c = o.cell(x, y)
            if c.char not in " ":
                print((x, y), repr(c.char), c.color, o.fact(x, y), look(game, x, y).text.replace("\n", " / ")[:80])
