from nhsdk import Game, KeyNeed, MenuNeed, YnNeed
from lib import clear, monsters, new_msgs, inventory


def grab(g: Game) -> None:
    cur = g.log.cursor
    g.press(",")
    if isinstance(g.need, MenuNeed):
        rows = [r for r in g.menu_rows() if r.selectable]
        print("here:", [r.text for r in rows])
        g.select(rows)
    clear(g)
    print(new_msgs(g, cur))


def main(game: Game) -> None:
    g = game
    for step in "ll":
        g.press(step)
        clear(g)
        grab(g)
    g.press("h"); clear(g); g.press("h"); clear(g)
    print(inventory(g))
    for i in range(6):
        es = [m for m in monsters(g) if m[2] == "e"]
        if not es:
            print("eye gone")
            break
        inv = inventory(g)
        cands = [l for l, t in inv if l not in "c" and ("(" not in t or "weapon" not in t) and
                 any(w in t for w in ("dagger", "arrow", "knife", "spear", "axe", "sword", "mace", "dart", "bolt", "club", "hammer", "pick", "bow", "flail", "staff", "trident", "javelin", "shuriken", "rock"))]
        if not cands:
            print("nothing to throw", inv)
            break
        cur = g.log.cursor
        g.press("t")
        if isinstance(g.need, YnNeed) and g.need.letters is not None and cands[0] not in g.need.letters:
            pass
        g.press(cands[0])
        if isinstance(g.need, YnNeed):
            print(g.need.prompt); g.press("y")
        if isinstance(g.need, KeyNeed) and g.need.kind == "direction":
            g.press("h")
        clear(g)
        print(new_msgs(g, cur))
    print(g.screen())
