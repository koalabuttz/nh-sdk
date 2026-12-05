"""Trapped in a dead-end pocket behind a floating eye: punch it (nothing else can reach us)."""
from nhsdk import Game, settle


def main(game: Game) -> None:
    for i in range(60):
        h = game.obs.hero
        assert h is not None
        eyes = [p for p in game.obs.find("e") if p == (h[0], h[1] + 1)]
        if not eyes:
            print("eye gone after", i)
            break
        game.press("F")
        game.press("j")
        settle(game)
        print(game.obs.stats.time, game.last.text if game.last else "")
    print("\n".join(m.text for m in game.log.last(15)))
    print(game.screen())
