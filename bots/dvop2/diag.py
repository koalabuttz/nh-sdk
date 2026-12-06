from nhsdk import Game


def main(game: Game) -> None:
    print(game.screen())
    game.count("s", 10)
    print(game.last)
    game.count("s", 10)
    print(game.last)
    print(game.obs.hero)
