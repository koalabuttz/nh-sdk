"""Debug exploration: print frontier candidates."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from nhsdk import Game
from play import Bot, DIRS


def main(game: Game) -> None:
    bot = Bot(game)
    o = game.obs
    hero = o.hero
    print("hero", hero)
    prev = bot.bfs(hero)  # type: ignore[arg-type]
    rows = o.rows()
    seen = bot.seen_set()
    print("reachable", len(prev), "seen", len(seen))
    for (x, y) in sorted(prev):
        blanks = [(x+dx, y+dy) for (dx, dy) in DIRS if 0 <= x+dx < 80 and 1 <= y+dy < 21 and rows[y+dy][x+dx] == " "]
        uns = [b for b in blanks if b not in seen]
        if uns or rows[y][x] == "+":
            print("frontier", (x, y), rows[y][x], uns[:3])
    pts: list[tuple[int, int]] = []
    for p in pts:
        c = o.cell(*p)
        print(p, repr(c.char), c.color, p in prev, bot.passable(*p))
    ft = bot.frontier_target()
    print("target", ft)
    print("search target", bot.search_target())
    print("searched", bot.lvl()["searched"])
    print("hero cell", repr(o.cell(*hero).char) if hero else None)  # noqa
    print("neighbors", bot.neighbors(*hero) if hero else None)
    for (dx, dy) in DIRS:
        if hero:
            c = o.cell(hero[0]+dx, hero[1]+dy)
            print((dx, dy), repr(c.char), c.color)
