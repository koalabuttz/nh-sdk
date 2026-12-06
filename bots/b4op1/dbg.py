from nhsdk import Game, settle, travel
import importlib.util, sys
from pathlib import Path

spec = importlib.util.spec_from_file_location("agent", Path(__file__).with_name("agent.py"))
assert spec and spec.loader
agent = importlib.util.module_from_spec(spec)
spec.loader.exec_module(agent)


def main(game: Game) -> None:
    settle(game)
    a = agent.Agent(game)
    s = game.obs.stats
    pv = a.bfs()
    fr = a.frontier(pv)
    print("frontier", fr[:30])
    lv = a.lvl()
    print("arrived", lv["arrived"], "turn", a.turn(), "xl", s.xl, "depth", s.depth)
    for i in range(25):
        h = game.obs.hero
        t = a.tick()
        print(i, t, h, "->", game.obs.hero, a.lvl().get("spot"), len(a.lvl()["searched"]), [m.text for m in game.log.last(1)])
