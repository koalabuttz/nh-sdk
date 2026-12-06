"""Melee the floating eye east of us (accepting the paralysis risk)."""
from nhsdk import Game, settle


def main(game: Game) -> None:
    settle(game)
    c = game.log.cursor
    for _ in range(8):
        h = game.obs.hero
        assert h is not None
        if game.obs.cell(h[0] + 1, h[1]).char != "e":
            break
        game.keys("Fl")
        settle(game)
    for m in game.log.since(c):
        print("  ", m.turn, m.text)
    print(game.obs.hero, game.obs.stats.hunger, game.obs.stats.time)
