"""b3hk3: push the boulder east along the corridor, waiting when a monster blocks it."""

from nhsdk import Game, settle


def main(game: Game) -> None:
    settle(game)
    pushes = 0
    for _ in range(60):
        if game.obs.stats.depth not in (None, 1):
            break
        before = game.obs.hero
        game.press("l")
        if game.obs.hero != before:
            pushes += 1
            continue
        print("blocked at", game.obs.hero, ":", game.last.text if game.last else "")
        game.count("s", 3)  # let the monster behind the boulder move away
    print("pushes", pushes, "hero now", game.obs.hero, "Dlvl", game.obs.stats.depth, "T", game.obs.stats.time)
    print(game.screen())
