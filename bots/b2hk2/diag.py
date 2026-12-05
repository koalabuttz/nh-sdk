"""hk2: frontier and position check. Run with: nhsdk run hk2 bots/hk2/diag.py"""

from nhsdk import Game
from lib import pos, bfs_frontier, travel, handle_prompts


def main(game: Game) -> None:
    handle_prompts(game)
    print("pos", pos(game), "cursor", game.obs.cursor, "at", game.obs.find("@"))
    f = bfs_frontier(game)
    print("frontier", f, "char", game.obs.cell(*f).char if f else None)
    if f:
        travel(game, f[0], f[1])
        print("after pos", pos(game), "cursor", game.obs.cursor, "msgs", [m.text for m in game.obs.messages][-3:])
