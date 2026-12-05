"""Wait (m-prefixed search) until the floating eye leaves the doorway."""
from nhsdk import Game, settle


def main(game: Game) -> None:
    h = game.obs.hero
    assert h is not None
    print("hero", h, "eyes", game.obs.find("e"))
    for i in range(400):
        near = [p for p in game.obs.find("e") if abs(p[0] - h[0]) <= 1 and abs(p[1] - h[1]) <= 1]
        if not near:
            print("eye moved after", i, "turns")
            break
        game.press("m")
        if game.at_command:
            game.press("s")
        settle(game)
        if (game.obs.stats.hp or 0) < 20:
            print("hp low, stop")
            break
    print(game.screen())
