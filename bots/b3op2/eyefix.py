from nhsdk import Game, look
from lib import Bot, clear, monsters, new_msgs, bfs


def main(game: Game) -> None:
    g = game
    b = Bot(g)
    h = g.obs.hero
    print("hero", h)
    assert h is not None
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            p = (h[0] + dx, h[1] + dy)
            c = g.obs.cell(*p)
            print(p, repr(c.char), c.color, look(g, *p).text.splitlines()[-1][:60])
    print("bfs size", len(bfs(g, h)))
    t0 = b.turn
    while b.turn - t0 < 500:
        b.handle_hunger()
        h = g.obs.hero
        if h is None:
            break
        eyes = [(x, y) for (x, y, ch) in monsters(g) if ch == "e"]
        adj = [e for e in eyes if max(abs(e[0] - h[0]), abs(e[1] - h[1])) <= 1]
        if b.adjacent_hostiles() and not adj:
            b.fight()
            continue
        if adj:
            if b.st.get("elb_pos") != list(h) or b.turn - int(b.st.get("elb_t", 0)) > 40:
                b.engrave_elbereth()
            g.count("s", 5)
            clear(g)
            continue
        # eye not adjacent: follow east along row
        if eyes and eyes[0][0] > h[0] and eyes[0][0] < 38:
            cur = g.log.cursor
            g.press("l")
            clear(g)
            continue
        print("eye at", eyes, "hero", h)
        break
    print(g.screen())
