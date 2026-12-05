import sys
sys.path.insert(0, "bots/b3sn1")
from nhsdk import Game, travel
from lib import *

def main(game: Game) -> None:
    for i in range(6):
        fr, _ = frontier(game)
        print(hero(game), fr[:6])
        fr.sort(key=lambda p: abs(p[0]-hero(game)[0])+abs(p[1]-hero(game)[1]))
        r = travel(game, fr[0][0], fr[0][1])
        print(r.reason, r.outcome.messages if r.outcome else None, hero(game))
