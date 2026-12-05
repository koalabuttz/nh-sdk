from nhsdk import Game, YnNeed, settle

def main(game: Game) -> None:
    m = game.mark()
    game.press("#")
    game.type("pray")
    if isinstance(game.need, YnNeed):
        game.press("y")
    settle(game)
    print(game.since(m).text)
    print(game.obs.stats.hp, game.obs.stats.hunger, game.obs.stats.time)
