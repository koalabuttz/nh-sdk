"""hk4: debug helper for explorer moves."""

from nhsdk import Game
from play import bfs, frontier, hero, DIRS, settle


def main(game: Game) -> None:
    settle(game)
    for i in range(4):
        me = hero(game)
        rows = game.obs.rows()
        fr = frontier(rows)
        fr.discard(me)
        path = bfs(rows, me, fr) if me else None
        print("me", me, "path", path[:3] if path else None, "fr", sorted(fr)[:6])
        for y in range(0, 4):
            print(repr(rows[y][60:75]))
        if path:
            game.press(DIRS[path[0]])
            print("msgs", [m.text for m in game.obs.messages], "need", game.need)
            settle(game)
