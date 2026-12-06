"""Frontier-explore and descend."""
from collections import deque
from nhsdk import LineNeed, AckNeed, Game, settle, travel, travel_to, look, Fact, YnNeed, MenuNeed

WALL = set("|-")
MAX_T = 4990
PRAYED: list[int] = []
BADFOOD = ('cockatrice', 'chickatrice', 'zombie', 'mummy', 'were', 'kobold', 'green slime', 'lizard', 'newt corpse x')
NOFOOD: list[int] = []
PEACE: set[tuple[int, int]] = set()
DIRS = {(-1,0):"h",(1,0):"l",(0,-1):"k",(0,1):"j",(-1,-1):"y",(1,-1):"u",(-1,1):"b",(1,1):"n"}


def walk_ok(game: Game, x: int, y: int, rows: list[str]) -> bool:
    c = rows[y][x]
    if c == " " or c == "e":
        return False
    if c in WALL:
        col = str(game.obs.cell(x, y).color)
        return col in ("brown", "yellow")  # open door
    return True


def visible_monsters(game: Game) -> list[tuple[int, int]]:
    out = []
    rows = game.obs.rows()
    for y in range(21):
        for x in range(80):
            c = rows[y][x]
            if (c.isalpha() or c in "@:;") and not game.obs.fact(x, y) & (Fact.PET | Fact.HERO | Fact.STATUE):
                out.append((x, y))
    return out


def dead_ends(game: Game, searched: dict[tuple[int, int], int]) -> tuple[int, int] | None:
    rows = game.obs.rows()
    h = game.obs.hero
    assert h
    seen = {h: 0}
    dq = deque([h])
    while dq:
        cx, cy = dq.popleft()
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                nx, ny = cx + dx, cy + dy
                if (dx or dy) and 0 <= nx < 80 and 0 <= ny < 21 and (nx, ny) not in seen and walk_ok(game, nx, ny, rows):
                    seen[(nx, ny)] = seen[(cx, cy)] + 1
                    dq.append((nx, ny))
    best: tuple[float, int, int] | None = None
    for (x, y), d in seen.items():
        if searched.get((x, y), 0) >= 2:
            continue
        unk = 0
        for dx in range(-2, 3):
            for dy in range(-2, 3):
                nx, ny = x + dx, y + dy
                if 1 <= nx < 79 and 1 <= ny < 20 and rows[ny][nx] == " ":
                    unk += 1
        sc = unk - d / 6.0 - 6 * searched.get((x, y), 0)
        if best is None or sc > best[0]:
            best = (sc, x, y)
    if best is None:
        return None
    return (best[1], best[2])


def in_mines(game: Game) -> bool:
    game.press("#")
    game.type("overview")
    txt = game.text()
    print("OVERVIEW:", txt.replace("\n", " | "))
    settle(game)
    if not game.at_command:
        game.cancel()
        settle(game)
    head = ""
    for ln in txt.split("\n"):
        if ln.startswith("The ") and ":" in ln:
            head = ln
        if "You are here" in ln:
            break
    return "Mines" in head


def elbereth(game: Game) -> None:
    game.press("E")
    for _ in range(6):
        n = game.need
        if n is None or game.at_command:
            break
        if isinstance(n, YnNeed):
            pt = n.prompt or ""
            if "add to" in pt or "write in the dust" in pt.lower() and "Do you want" in pt:
                game.press("n")
            elif "write with" in pt or "-" in (n.choices or "") or True:
                game.press("-")
        elif isinstance(n, LineNeed):
            game.type("Elbereth")
        elif isinstance(n, AckNeed):
            game.ack()
        else:
            game.cancel()
            break
    print("elbereth:", game.last.messages if game.last else None)


def ate_recently(game: Game) -> bool:
    return False


def clear(game: Game) -> bool:
    r = settle(game)
    if r.ok:
        return True
    n = game.need
    if isinstance(n, YnNeed) and not (n.prompt or "").startswith("What do you want"):
        game.press("n")
    else:
        game.cancel()
    return settle(game).ok


def adjacent_foe(game: Game) -> str | None:
    h = game.obs.hero
    assert h
    hx, hy = h
    rows = game.obs.rows()
    for (dx, dy), k in DIRS.items():
        x, y = hx + dx, hy + dy
        if 0 <= x < 80 and 0 <= y < 21:
            c = rows[y][x]
            if c == "e":
                continue
            if c.isalpha() or c in "&@':;":
                if game.obs.fact(x, y) & Fact.PET:
                    continue
                if (x, y) in PEACE:
                    continue
                lk = look(game, x, y)
                if "peaceful" in lk.text or "tame" in lk.text or "statue" in lk.text:
                    PEACE.add((x, y))
                    continue
                return k
    return None


def frontier(game: Game, visited: set[tuple[int, int]], bad: set[tuple[int, int]]) -> tuple[int, int, int] | None:
    rows = game.obs.rows()
    h = game.obs.hero
    assert h
    hx, hy = h
    seen = {(hx, hy): 0}
    dq = deque([(hx, hy)])
    while dq:
        cx, cy = dq.popleft()
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if dx == dy == 0:
                    continue
                nx, ny = cx + dx, cy + dy
                if not (0 <= nx < 80 and 0 <= ny < 21) or (nx, ny) in seen:
                    continue
                if not walk_ok(game, nx, ny, rows):
                    continue
                if dx and dy and (rows[cy][nx] in WALL or rows[ny][cx] in WALL):
                    pass
                seen[(nx, ny)] = seen[(cx, cy)] + 1
                dq.append((nx, ny))
    best: tuple[int, int, int] | None = None
    for (x, y), d in seen.items():
        if (x, y) in visited or (x, y) in bad:
            continue
        unk = False
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                nx, ny = x + dx, y + dy
                if 0 <= nx < 80 and 0 <= ny < 21 and rows[ny][nx] == " ":
                    unk = True
        if unk and (best is None or d < best[0]):
            best = (d, x, y)
    return best


def main(game: Game) -> None:
    depth = game.obs.stats.depth or 1
    visited: set[tuple[int, int]] = set()
    bad: dict[tuple[int, int], int] = {}
    steps = 0
    stuck = 0
    prev_depth = depth
    prev_pos = (0, 0)
    badstairs: dict[int, set[tuple[int, int]]] = {}
    rests = 0
    elb = 0
    triedfood: set[tuple[int, int]] = set()
    lastfoe: tuple[int, int] | None = None
    searched: dict[tuple[int, int], int] = {}
    while steps < 700 and (game.obs.stats.time or 0) < MAX_T:
        steps += 1
        if steps % 25 == 0:
            print('step', steps, 'T', game.obs.stats.time, game.obs.hero)
        if not clear(game):
            print("cannot clear", game.need)
            return
        st = game.obs.stats
        hp = st.hp or 0
        hpm = st.hp_max or 1
        dn = st.depth or 1
        if dn != depth:
            print("NEW LEVEL", st.depth, "T", st.time, "HP", st.hp, st.hp_max)
            depth = dn
            PEACE.clear()
            if dn > prev_depth and dn <= 5 and in_mines(game):
                print("IN MINES, going back up")
                clear(game)
                badstairs.setdefault(prev_depth, set()).add(prev_pos)
                game.press("<")
                clear(game)
                depth = game.obs.stats.depth or 1
                visited = set()
                bad = {}
                searched = {}
                continue
            prev_depth = dn
            visited = set()
            bad = {}
            searched = {}
            triedfood = set()
            elb = 0
        k = adjacent_foe(game)
        tnow = st.time or 0
        can_pray = tnow > 250 and (not PRAYED or tnow - PRAYED[-1] >= 700)
        weak = st.hunger in ("Weak", "Fainting")
        if can_pray and (weak or hp * 7 <= hpm or hp <= 5):
            PRAYED.append(tnow)
            game.press("#")
            game.type("pray")
            if isinstance(game.need, YnNeed):
                game.press("y")
            settle(game)
            print("prayed", game.last)
            continue
        if k is not None and hp * 5 < hpm * 2 and elb < 3:
            elb += 1
            elbereth(game)
            clear(game)
            for _ in range(8):
                game.keys("msmsmsmsms")
                clear(game)
                st2 = game.obs.stats
                if (st2.hp or 0) * 10 >= (st2.hp_max or 1) * 7 or (st2.hp or 0) < hp:
                    break
            continue
        if k is None and lastfoe is not None and st.hunger:
            fx0, fy0 = lastfoe
            lastfoe = None
            h0 = game.obs.hero
            if h0 and max(abs(fx0 - h0[0]), abs(fy0 - h0[1])) == 1:
                game.press(DIRS[(fx0 - h0[0], fy0 - h0[1])])
                clear(game)
                game.press("e")
                n = game.need
                if isinstance(n, YnNeed):
                    pt = n.prompt or ""
                    if "corpse" in pt and not any(w in pt for w in BADFOOD):
                        game.press("y")
                        print("eating:", pt)
                    else:
                        game.press("n")
                        if game.need is not None and not game.at_command:
                            game.cancel()
                clear(game)
                continue
        if k is None and st.hunger and not visible_monsters(game):
            cands = [p for p in game.obs.find("%") if p not in triedfood]
            h1 = game.obs.hero
            if cands and h1:
                tx1, ty1 = min(cands, key=lambda p: abs(p[0] - h1[0]) + abs(p[1] - h1[1]))
                if abs(tx1 - h1[0]) + abs(ty1 - h1[1]) < 40:
                    r5 = travel(game, tx1, ty1)
                    if game.obs.hero == (tx1, ty1):
                        triedfood.add((tx1, ty1))
                        game.press("e")
                        n = game.need
                        if isinstance(n, YnNeed):
                            pt = n.prompt or ""
                            if "corpse" not in pt and "eat" in pt:
                                game.press("y")
                                print("eating:", pt)
                            else:
                                game.press("n")
                                if not game.at_command:
                                    game.cancel()
                        clear(game)
                    elif r5.reason == "no_progress":
                        triedfood.add((tx1, ty1))
                    continue
        if k is not None:
            hh = game.obs.hero
            if hh:
                for (ddx, ddy), kk in DIRS.items():
                    if kk == k:
                        lastfoe = (hh[0] + ddx, hh[1] + ddy)
        if k is None and hp * 2 < hpm and not visible_monsters(game) and rests < 8:
            rests += 1
            game.count("s", 15)
            clear(game)
            continue
        if k is None and hp * 2 >= hpm:
            rests = 0
        if k:
            game.press(k)
            clear(game)
            continue
        h = game.obs.hero
        assert h
        hx, hy = h
        visited.add((hx, hy))
        stairs = [p for p in game.obs.find(">") if p not in badstairs.get(depth, set())]
        if stairs:
            sx0, sy0 = min(stairs, key=lambda p: abs(p[0] - hx) + abs(p[1] - hy))
            r = travel(game, sx0, sy0)
            if r.reason == "arrived" or game.obs.hero == (sx0, sy0):
                prev_pos = (sx0, sy0)
                prev_depth = depth
                game.press(">")
                continue
            if r.reason == "stopped":
                continue
        # on stairs?
        fr = frontier(game, visited, set(bad))
        if fr is None:
            print("no frontier; bad=", sorted(bad)[:10], "hero", hx, hy, "T", st.time)
            if bad:
                bad = {}
                continue
            de = dead_ends(game, searched)
            if de:
                tx, ty = de
                r2 = travel(game, tx, ty)
                if game.obs.hero == (tx, ty):
                    game.count("s", 15)
                    searched[(tx, ty)] = searched.get((tx, ty), 0) + 1
                elif r2.reason == "no_progress":
                    searched[(tx, ty)] = 99
            else:
                game.count("s", 10)
                searched = {}
            continue
        _, fx, fy = fr
        r = travel(game, fx, fy)
        if r.reason == "no_progress":
            bad[(fx, fy)] = bad.get((fx, fy), 0) + 1
            print("noprog", fx, fy, hx, hy, r.outcome.messages)
            # try stepping toward it
            sx = (fx > hx) - (fx < hx)
            sy = (fy > hy) - (fy < hy)
            game.press(DIRS[(sx, sy)])
            for _ in range(6):
                if game.last is None or not any("locked" in m.text for m in game.last.messages):
                    break
                game.press("^D")
                game.press(DIRS[(sx, sy)])
                clear(game)
        elif r.reason == "arrived":
            visited.add((fx, fy))
    print(game.screen())
    print(game.obs.stats.depth, game.obs.stats.time)
