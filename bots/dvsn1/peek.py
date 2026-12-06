from nhsdk import Game
import dive
def main(game: Game) -> None:
    print(dive.frontier(game, set(), set()))
    print(game.obs.cell(75,5), game.obs.cell(76,5))
    for x in range(70,80): print(x, repr(game.obs.rows()[5][x]), game.obs.cell(x,5).color)
