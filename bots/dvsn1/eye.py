from nhsdk import Game, settle, YnNeed
def main(game: Game) -> None:
    game.press("t")
    print(game.need)
    n = game.need
    if isinstance(n, YnNeed):
        print(n.letters)
        game.press("b")
        print(game.need)
        game.press("j")
    settle(game)
    print(game.last)
    print(game.screen())
