"""Search at the two corridor dead ends of the explored Dlvl 3 (no fighting)."""

from nhsdk import Game, settle, travel

SPOTS = [(33, 5), (25, 8)]


def main(game: Game) -> None:
    for _ in range(4):
        for x, y in SPOTS:
            if game.obs.hero != (x, y):
                r = travel(game, x, y)
                settle(game)
                print("travel", (x, y), "->", r.reason, "hero", game.obs.hero)
            if game.obs.hero == (x, y):
                game.count("s", 20)
                settle(game)
                print("searched at", (x, y), "T", game.obs.stats.time, "hp", game.obs.stats.hp)
        if game.obs.find(">"):
            print("down stairs now visible:", game.obs.find(">"))
            return
