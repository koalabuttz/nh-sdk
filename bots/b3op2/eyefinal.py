from nhsdk import Game, KeyNeed, YnNeed, look
from lib import Bot, DIRS, clear, inventory, monsters, new_msgs


def main(game: Game) -> None:
    g = game
    b = Bot(g)
    clear(g)
    inv = inventory(g)
    print(inv)
    for _ in range(12):
        h = g.obs.hero
        assert h is not None
        eyes = [(x, y) for (x, y, ch) in monsters(g) if ch == "e"
                and max(abs(x - h[0]), abs(y - h[1])) == 1]
        if not eyes:
            print("no adjacent eye")
            break
        ex, ey = eyes[0]
        print("eye", (ex, ey), look(g, ex, ey).text.splitlines()[-1])
        miss = [l for l, t in inventory(g) if ("dart" in t or "dagger" in t)
                and "(weapon in" not in t]
        if not miss:
            print("no missiles left")
            break
        cur = g.log.cursor
        g.press("t")
        g.press(miss[0])
        if isinstance(g.need, YnNeed):
            g.press("n")
        if isinstance(g.need, KeyNeed) and g.need.kind == "direction":
            g.press(DIRS[(ex - h[0], ey - h[1])])
        clear(g)
        print(new_msgs(g, cur))
    b.handle_hunger()
    print(g.screen())
