from nhsdk import Game, look, settle


def main(game: Game) -> None:
    settle(game)
    for ch in "%$":
        for (x, y) in game.obs.find(ch):
            print((x, y), look(game, x, y).text)
            settle(game)
