"""Kill the floating eye west of us: throw the dagger, then melee."""
from nhsdk import Game, KeyNeed, YnNeed, settle


def main(game: Game) -> None:
    settle(game)
    c = game.log.cursor
    game.press("t")
    if isinstance(game.need, YnNeed):
        print("throw prompt", game.need.prompt)
        game.press("b")
    if isinstance(game.need, KeyNeed) and game.need.kind == "direction":
        game.press("h")
    settle(game)
    for _ in range(6):
        h = game.obs.hero
        assert h is not None
        if game.obs.cell(h[0] - 1, h[1]).char != "e":
            break
        game.keys("Fh")
        settle(game)
    for m in game.log.since(c):
        print("  ", m.text)
    print(game.obs.hero, game.obs.stats.hunger)
