from nhsdk import Game
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent))
from lib import drive, show


def main(game: Game) -> None:
    drive(game, "<sel:l><sel:y><ack><sel:n>")
    show(game)
