from nhsdk import Game
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent))
from lib import *


def main(game: Game) -> None:
    print("HP", hp(game), "dlvl", dlvl(game))
    st = game.obs.find("<")
    if st:
        for _ in range(6):
            if hero(game) == st[0]:
                game.press("<"); clear_prompts(game); break
            travel(game, *st[0])
    print("HP", hp(game), "dlvl", dlvl(game))
    show(game)
