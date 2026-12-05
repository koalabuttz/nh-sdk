from nhsdk import Game
def main(game: Game) -> None:
    for m in game.log.last(15): print(m.turn, m.text)
