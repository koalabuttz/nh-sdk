from nhsdk import Game
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent))
from lib import *


def main(game: Game) -> None:
    for _ in range(80):
        lo, mx = hp(game)
        if lo * 4 >= mx * 3: break
        if monsters(game):
            fight(game, 10)
        game.keys("s" * 10)
        clear_prompts(game)
    print("HP", hp(game), "turn", game.obs.status_text("time"))
    show(game)
