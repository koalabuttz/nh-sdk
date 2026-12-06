import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from nhsdk import Game
from lib import run


def main(game: Game) -> None:
    run(game, 4900, max_steps=1500, verbose=False)
    print(game.screen())
