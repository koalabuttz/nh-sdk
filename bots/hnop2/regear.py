from nhsdk import Game, MenuNeed, YnNeed, Fact, look, travel, here, settle


def main(game: Game) -> None:
    o = game.obs
    for (x, y) in o.find(")") + o.find("["):
        print((x, y), o.fact(x, y), look(game, x, y).text.replace("\n", " / ")[:100])
    settle(game)
    r = travel(game, 35, 8)
    if not r.ok:
        r = travel(game, 35, 8)
    print(r.reason, game.obs.hero)
    if game.obs.hero == (35, 8):
        print(here(game).text)
        game.press(",")
        if isinstance(game.need, MenuNeed):
            rows = [r for r in game.menu_rows() if r.selectable]
            print([r.text for r in rows])
            want = [r for r in rows if "long sword" in r.text or "shield" in r.text or "armor" in r.text]
            game.select(want)
        settle(game)
        print(game.last)
