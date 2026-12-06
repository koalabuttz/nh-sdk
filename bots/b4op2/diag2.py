from nhsdk import Game, travel, settle


def main(game: Game) -> None:
    print(game.obs.hero, game.obs.find(">"))
    for t in game.obs.find(">"):
        r = travel(game, *t)
        settle(game)
        print(t, r)
