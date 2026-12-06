"""Debug: overlay reachability on the map."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from nhsdk import Game
from play import Bot


def main(game: Game) -> None:
    bot = Bot(game)
    o = game.obs
    hero = o.hero
    assert hero is not None
    prev = bot.bfs(hero)
    rows = o.rows()
    seen = bot.seen_set()
    out = []
    for y in range(21):
        line = ""
        for x in range(80):
            ch = rows[y][x]
            if (x, y) in prev:
                line += "R" if ch in ".#" else ch
            elif bot.passable(x, y) and ch != " ":
                line += "X"
            elif ch == " " and (x, y) in seen:
                line += ","
            else:
                line += ch
        out.append("%2d %s" % (y, line.rstrip()))
    print("\n".join(out))
    print("doors", sorted(bot.doors))
    for p in [(49, 8), (37, 2), (39, 3), (56, 11)]:
        c = o.cell(*p)
        print(p, repr(c.char), c.color)
