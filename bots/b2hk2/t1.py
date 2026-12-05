"""hk2: test travel and explore. Run with: nhsdk run hk2 bots/hk2/t1.py"""

from nhsdk import Game
from lib import pos, travel, bfs_frontier, handle_prompts


def main(game: Game) -> None:
    handle_prompts(game)
    print("pos", pos(game))
    f = bfs_frontier(game)
    print("frontier", f)
    if f:
        travel(game, f[0], f[1])
    print(game.screen())
    print("pos now", pos(game), "turn", game.obs.status_text("time"))
