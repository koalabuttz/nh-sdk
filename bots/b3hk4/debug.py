"""b3hk4: read-only probe of the current screen (no game time)."""

from nhsdk import Game


def main(game: Game) -> None:
    obs = game.obs
    print("need:", game.need)
    print("cursor:", obs.cursor, "cell there:", obs.cell(22, 13), "fact:", obs.fact(22, 13))
    for m in game.log.last(8):
        print("msg:", m.text)
    for c in ((22, 13), (21, 13), (23, 13), (22, 12), (22, 14)):
        print(c, repr(obs.cell(*c).char), obs.fact(*c))
    print(game.screen(full=True)[:2000])
