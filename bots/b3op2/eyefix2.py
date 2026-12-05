from nhsdk import Game, KeyNeed, YnNeed
from lib import Bot, clear, monsters, new_msgs


def eye_adj(g: Game) -> bool:
    h = g.obs.hero
    if h is None:
        return False
    return any(ch == "e" and max(abs(x - h[0]), abs(y - h[1])) <= 1
               for (x, y, ch) in monsters(g))


def main(game: Game) -> None:
    g = game
    b = Bot(g)
    clear(g)
    cur = g.log.cursor
    g.press("t")
    if isinstance(g.need, YnNeed):
        g.press("a")
    if isinstance(g.need, YnNeed):
        g.press("y")
    if isinstance(g.need, KeyNeed) and g.need.kind == "direction":
        g.press("l")
    clear(g)
    print("throw:", new_msgs(g, cur))
    n = 0
    while eye_adj(g) and n < 15:
        b.handle_hunger()
        hs = str(g.obs.stats.hunger)
        if ("Weak" in hs or "Faint" in hs):
            print("weak and cannot pray; waiting", b.turn)
        cur = g.log.cursor
        g.press("F")
        g.press("l")
        clear(g)
        n += 1
        print(b.turn, g.obs.stats.hp, hs, new_msgs(g, cur)[-3:])
    b.save()
    print(g.screen())
