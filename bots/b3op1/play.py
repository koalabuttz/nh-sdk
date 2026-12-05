"""Main play loop. Edit the constants per run."""
from nhsdk import Game
from lib import Agent, logw

MAX_ITERS = 4000
STOP_DEPTH = 99


def main(game: Game) -> None:
    logw("===== run start T%s" % game.obs.stats.time)
    a = Agent(game)
    a.play(max_iters=MAX_ITERS, stop_depth=STOP_DEPTH)
    print("STOP:", a.stop_reason)
    for e in a.events[-40:]:
        print(e)
    if game.ending:
        print("ENDING:", game.ending)
    if not game.closed:
        print(game.screen())
