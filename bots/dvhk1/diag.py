"""dvhk1: list search candidates (no game time)."""

from nhsdk import Game
from dive import bfs, cell_char, passable, DIRS, search_spot


def main(game: Game) -> None:
    d = bfs(game)
    cands = []
    for pos, dd in sorted(d.items(), key=lambda kv: kv[1]):
        if not dd or cell_char(game, *pos) not in "#@":
            continue
        opened = sum(1 for dx, dy in DIRS.values() if passable(game, pos[0] + dx, pos[1] + dy))
        if opened <= 2:
            cands.append((pos, dd, opened))
    print("candidates", len(cands), cands[:12])
    print("first", search_spot(game, d, set()))
