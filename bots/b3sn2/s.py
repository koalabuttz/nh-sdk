from nhsdk import Game, settle
def main(game: Game) -> None:
    hx, hy = game.obs.hero or (0, 0)
    print("hero", hx, hy)
    for (px, py) in [(22, 12), (23, 10), (24, 12), (23, 13), (22, 10), (24, 13)]:
        game.press("_"); game.position(px, py); settle(game)
        game.count("s", 12)
        settle(game)
        rows = game.obs.rows()
        print((px, py), game.obs.hero, game.obs.stats.time, rows[9][20:27], rows[12][20:27])
        if any("." in r[19:28] and r[19:28].count("+") for r in rows[8:15]):
            break
    print(game.screen())
