from nhsdk import Game, YnNeed, settle


def do(game: Game, cmd: str, letter: str) -> None:
    m = game.mark()
    game.press(cmd)
    if isinstance(game.need, YnNeed):
        game.press(letter)
    settle(game)
    print(cmd, letter, "->", game.since(m).text.replace("\n", " / "))


def main(game: Game) -> None:
    do(game, "e", "i")
    do(game, "e", "h")
    do(game, "W", "g")
    for _ in range(6):
        if game.at_command:
            break
        game.ack() if not isinstance(game.need, YnNeed) else game.cancel()
    settle(game)
    do(game, "W", "c")
    print(game.screen())
    print(game.obs.find(")"), game.obs.find("["), game.obs.find("%"))
