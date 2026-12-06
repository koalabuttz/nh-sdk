from pathlib import Path
from typing import Any
from nhsdk import Game
import importlib.util
spec = importlib.util.spec_from_file_location("dive", str(Path(__file__).with_name("dive.py")))
assert spec is not None and spec.loader is not None
dive: Any = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dive)


def main(game: Game) -> None:
    bot = dive.Bot(game, {"max_actions": 10})
    bot.load_level(game.obs.stats.depth or 1)
    h = game.obs.hero
    assert h is not None
    print("hero", h, "bad", sorted(bot.bad), "doors", sorted(bot.doors))
    for y in range(0, 4):
        print("ROW", y, [(x, game.obs.rows()[y][x], game.obs.cell(x, y).color) for x in range(1, 7)])
    print("frontier path", bot.bfs(h, bot.is_frontier))
    print("frontier path no-avoid", bot.bfs(h, bot.is_frontier, avoid_mon=False))
    print("neighbors passable", [(d, bot.passable(h[0]+d[0], h[1]+d[1], game.obs.rows()[h[1]+d[1]][h[0]+d[0]])) for d in dive.DIRS])
