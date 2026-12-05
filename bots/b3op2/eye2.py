from nhsdk import Game, KeyNeed, MenuNeed, YnNeed
from lib import clear, monsters, new_msgs, inventory


def main(game: Game) -> None:
    g = game
    for i in range(6):
        cur = g.log.cursor
        h0 = g.obs.hero
        g.press("h")
        if isinstance(g.need, YnNeed):
            g.press("n")
        clear(g)
        print("move:", new_msgs(g, cur), g.obs.hero)
        if g.obs.hero == h0:
            continue
        cur = g.log.cursor
        g.press("e")
        while isinstance(g.need, YnNeed) and "eat it?" in g.need.prompt:
            print(g.need.prompt)
            if "floating eye corpse" in g.need.prompt:
                g.press("y")
            else:
                g.press("n")
        clear(g)
        print("eat:", new_msgs(g, cur))
        cur = g.log.cursor
        g.press(",")
        if isinstance(g.need, MenuNeed):
            rows = [r for r in g.menu_rows() if r.selectable and any(w in r.text for w in ("dagger", "spear", "dart"))]
            print("pick:", [r.text for r in rows])
            if rows:
                g.select(rows)
            else:
                g.cancel()
        clear(g)
        print("pickup:", new_msgs(g, cur))
    inv = inventory(g)
    print(inv)
    sp = [l for l, t in inv if "spear" in t]
    if sp:
        g.press("w"); g.press(sp[0]); clear(g)
    print(g.screen())
