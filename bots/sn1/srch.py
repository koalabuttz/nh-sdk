from nhsdk import Game
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent))
from lib import *


def main(game: Game) -> None:
    x, y, n = (int(v) for v in (Path(__file__).parent / "cap.txt").read_text().split())
    travel(game, x, y)
    game.keys("s" * n)
    clear_prompts(game)
    show(game)
