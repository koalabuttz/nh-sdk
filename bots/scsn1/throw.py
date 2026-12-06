import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from nhsdk import Game, YnNeed, settle
from lib import Bot


def main(game: Game) -> None:
    b = Bot(game)
    b.clear()
    for item in ("b", "a"):
        hx, hy = b.hero()
        if game.obs.rows()[hy][hx + 1] != "e":
            break
        game.press("t")
        print(game.need)
        game.press(item)
        print(game.need)
        if isinstance(game.need, YnNeed):
            game.press("y")
        game.press("l")
        b.clear()
        print(game.last.messages if game.last else "")
    hx, hy = b.hero()
    print(game.obs.rows()[hy][hx - 2:hx + 4])
