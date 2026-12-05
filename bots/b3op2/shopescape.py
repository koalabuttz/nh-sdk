from nhsdk import Game, MenuNeed, YnNeed, look, travel
from lib import DIRS, clear, inventory, monsters, new_msgs


def main(game: Game) -> None:
    g = game
    clear(g)
    # kill the lichen
    for _ in range(10):
        h = g.obs.hero
        assert h is not None
        lich = [(x, y) for (x, y, ch) in monsters(g) if ch == "F"
                and max(abs(x - h[0]), abs(y - h[1])) == 1]
        if not lich:
            break
        dx, dy = lich[0][0] - h[0], lich[0][1] - h[1]
        cur = g.log.cursor
        g.press("F")
        g.press(DIRS[(dx, dy)])
        clear(g)
        print(new_msgs(g, cur))
    # price scrolls
    scrolls = []
    for (x, y) in g.obs.find("?"):
        if 4 < x < 13 and 13 < y < 19:
            t = look(g, x, y).text
            clear(g)
            print((x, y), t.splitlines()[-1])
            scrolls.append(((x, y), t))
    pri = sorted(scrolls, key=lambda s: (0 if ("100 z" in s[1] or "133 z" in s[1]) else 1))
    for (p, t) in pri[:5]:
        if not ("100 z" in t or "133 z" in t):
            continue
        r = travel(g, *p)
        clear(g)
        if g.obs.hero != p:
            print("cannot reach", p, r.reason)
            continue
        cur = g.log.cursor
        g.press(",")
        if isinstance(g.need, MenuNeed):
            rows = [x for x in g.menu_rows() if x.selectable and "scroll" in x.text]
            g.select(rows[:1])
        clear(g)
        ms = new_msgs(g, cur)
        print("pick", ms)
        letter = None
        for m in ms:
            if " - " in m and "scroll" in m:
                letter = m[0]
        if letter is None:
            continue
        cur = g.log.cursor
        g.press("r")
        g.press(letter)
        for _ in range(4):
            if isinstance(g.need, YnNeed):
                print("Q", g.need.prompt)
                g.press("n")
        clear(g)
        print("read", new_msgs(g, cur), g.obs.hero, g.obs.stats.depth)
        h = g.obs.hero
        if h is not None and not (4 < h[0] < 13 and 13 < h[1] < 19):
            print("OUT OF SHOP")
            break
    print(g.screen())
