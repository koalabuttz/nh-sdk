from nhsdk import Game, settle, travel
def main(game: Game) -> None:
    for tgt in [(36, 11), (38, 13), (31, 15)]:
        for _ in range(6):
            r = travel(game, *tgt); print(tgt, r.reason, game.obs.hero, game.obs.stats.hp)
            if r.reason in ("arrived", "no_progress", "prompt"):
                break
    for _ in range(3):
        game.press("H")
    print(game.screen())
