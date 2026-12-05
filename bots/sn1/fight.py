from nhsdk import Game
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent))
from lib import fight, show


def main(game: Game) -> None:
    fight(game)
    show(game)
