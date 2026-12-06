from nhsdk import Game, YnNeed, settle


def main(game: Game) -> None:
    m = game.mark()
    game.press("#")
    game.type("pray")
    if isinstance(game.need, YnNeed):
        game.press("y")
    settle(game)
    print(game.since(m).text)
    game.press("i")
    print(game.text())
    game.cancel()
    settle(game)
    print(game.screen())
