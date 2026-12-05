from nhsdk import Game
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent))
from lib import explore_step, show, hp, dlvl


def main(game: Game) -> None:
    """keys.txt holds the max dungeon level to reach before stopping."""
    cap = int((Path(__file__).parent / "cap.txt").read_text().strip() or 3)
    last = ""
    stuck = 0
    for i in range(500):
        lo, mx = hp(game)
        if lo * 10 < mx * 4:
            print("LOW HP stop"); break
        s = explore_step(game)
        if s == "stuck" or s == "nofood":
            stuck += 1
            if stuck > 8: print("STUCK"); break
        else:
            stuck = 0
        if s == "descended" and dlvl(game) >= cap:
            print("CAP"); break
        last = s
    print(last, "turn", game.obs.status_text("time"))
    show(game)
