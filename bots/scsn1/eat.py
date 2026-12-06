import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from nhsdk import Game, settle
from lib import eat


def main(game: Game) -> None:
    print(eat(game))
    print(game.obs.stats.hunger, game.obs.stats.time)
