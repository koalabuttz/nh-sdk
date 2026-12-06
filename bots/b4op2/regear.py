from nhsdk import Game, MenuNeed, YnNeed, settle, travel


def pick(game: Game) -> None:
    game.press(",")
    if isinstance(game.need, MenuNeed):
        rows = [r for r in game.menu_rows() if r.selectable]
        print("pickup menu:", [r.text for r in rows])
        game.select(rows)
    settle(game)


def main(game: Game) -> None:
    spots = [p for ch in ")[%" for p in game.obs.find(ch) if p[1] <= 5]
    print(spots)
    for (x, y) in spots:
        for _ in range(5):
            r = travel(game, x, y)
            settle(game)
            if game.obs.hero == (x, y):
                break
        print("at", game.obs.hero, r.reason)
        m = game.mark()
        pick(game)
        print(game.since(m).text)
    game.press("i")
    print(game.text())
    game.cancel()
    settle(game)
