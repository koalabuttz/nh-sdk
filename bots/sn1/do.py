from nhsdk import Game
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent))
from lib import drive, show


def main(game: Game) -> None:
    spec = (Path(__file__).parent / "keys.txt").read_text().rstrip("\n")
    if spec:
        drive(game, spec)
    show(game)
