"""dvhk1: print the recent messages, then pray (HP 1 of 16, no food)."""

from nhsdk import Game, YnNeed, settle


def main(game: Game) -> None:
    print("recent:", [str(m) for m in game.log.last(12)])
    m = game.mark()
    game.press("#")
    game.type("pray")
    if isinstance(game.need, YnNeed):
        game.press("y")
    settle(game)
    print(game.since(m).text)
    print("HP", game.obs.stats.hp, "/", game.obs.stats.hp_max, "hunger", game.obs.stats.hunger, "T", game.obs.stats.time)
