import sys
sys.path.insert(0, "bots/b3sn1")
from nhsdk import Game
from lib import *
def main(game: Game) -> None:
    load = load_vis(2)
    print(len(load), hero(game))
    fr, seen = frontier(game)
    print(len(seen), fr[:5], (33,11) in seen, (27,11) in seen,(8,3) in seen)
    print(sorted(seen)[:5], max(p[0] for p in seen))
