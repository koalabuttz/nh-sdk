"""Boxed in a corridor between two floating eyes: melee the east one (last resort)."""
from nhsdk import Game, YnNeed, settle


def main(game: Game) -> None:
    settle(game)
    if not game.at_command:
        game.cancel()
        settle(game)
    h = game.obs.hero
    assert h is not None
    print("hero", h, "eyes", game.obs.find("e"), game.obs.stats.hunger)
    for i in range(30):
        h = game.obs.hero
        if h is None:
            break
        east = (h[0] + 1, h[1])
        if game.obs.cell(*east).char != "e":
            print("east eye gone after", i)
            break
        game.press("F")
        game.press("l")
        r = settle(game)
        if isinstance(game.need, YnNeed):
            print("question:", game.need.prompt)
            break
        print(game.obs.stats.time, game.obs.stats.hp, game.obs.stats.hunger, "|", r.outcome.text.replace("\n", " / ")[:200])
        if game.closed:
            break
