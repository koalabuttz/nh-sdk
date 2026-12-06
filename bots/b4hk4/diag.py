"""b4hk4: diagnose why exploration stalls. Travel to each corridor frontier cell and report."""

from nhsdk import Game, settle, travel
from play import DIRS, MAP_H, MAP_W, walkable


def main(game: Game) -> None:
    settle(game)
    rows = game.obs.rows()
    cands: list[tuple[int, int]] = []
    for y in range(MAP_H):
        for x in range(MAP_W):
            if rows[y][x] == "#" and any(
                0 <= x + dx < MAP_W and 0 <= y + dy < MAP_H and rows[y + dy][x + dx] == " "
                for dx, dy in DIRS.values()
            ):
                cands.append((x, y))
    print("corridor cells with unknown neighbours:", cands)
    for x, y in cands[:6]:
        r = travel(game, x, y)
        print("travel to", (x, y), "->", r.reason, "hero", game.obs.hero, "msgs", [m.text for m in r.outcome.messages][:3] if r.outcome else None)
        if r.reason == "arrived":
            break
