"""General diving bot. Edit CONFIG constants; run repeatedly."""
import json
from collections import deque
from pathlib import Path

from nhsdk import (Fact, Game, GameOver, YnNeed, settle, travel, travel_to)

MAX_STEPS = 1500          # loop iterations per run
TURN_STOP = 5000
DIVE = True
STATE = Path(__file__).with_name("state.json")

DIRS = {(-1, 0): "h", (1, 0): "l", (0, -1): "k", (0, 1): "j",
        (-1, -1): "y", (1, -1): "u", (-1, 1): "b", (1, 1): "n"}
WALK = set(".#<>{_^)[%?!/=(*$\",:+0'")
LETTERS = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ@&;:'")
NOATTACK = set("eF")


def hero(game: Game) -> tuple[int, int]:
    h = game.obs.hero
    assert h is not None
    return h


class S:
    def __init__(self, game: Game) -> None:
        s = game.obs.stats
        self.hp = s.hp or 0
        self.hp_max = s.hp_max or 1
        self.time = s.time or 0
        self.depth = s.depth or 1
        self.xl = s.xl or 1
        self.hunger = s.hunger


def load(game: Game) -> dict[str, int | str]:
    s: dict[str, int | str] = {}
    if STATE.exists():
        s = json.loads(STATE.read_text())
    if s.get("character") != game.character:
        s = {"character": game.character or "", "prayed": -9999}
    return s


def save(s: dict[str, int | str]) -> None:
    STATE.write_text(json.dumps(s))


def monsters_adjacent(game: Game, ignore: set[tuple[int, int]]) -> list[tuple[int, int]]:
    o = game.obs
    hx, hy = hero(game)
    rows = o.rows()
    pets = set(o.where(Fact.PET))
    stat = set(o.where(Fact.STATUE))
    out = []
    for (dx, dy) in DIRS:
        x, y = hx + dx, hy + dy
        if not (0 <= x < 80 and 0 <= y < 21):
            continue
        c = rows[y][x]
        if c in LETTERS and (x, y) not in pets and (x, y) not in stat and (x, y) not in ignore:
            out.append((x, y))
    return out


def visible_monsters(game: Game) -> list[tuple[int, int]]:
    o = game.obs
    rows = o.rows()
    pets = set(o.where(Fact.PET))
    stat = set(o.where(Fact.STATUE))
    me = hero(game)
    out = []
    for y in range(21):
        for x in range(80):
            if rows[y][x] in LETTERS and (x, y) not in pets and (x, y) not in stat and (x, y) != me:
                out.append((x, y))
    return out


def frontier(game: Game, bad: set[tuple[int, int]]) -> tuple[int, int] | None:
    o = game.obs
    rows = o.rows()
    hx, hy = hero(game)
    seen = {(hx, hy): 0}
    dq: deque[tuple[int, int]] = deque([(hx, hy)])
    best = None
    while dq:
        x, y = dq.popleft()
        if (x, y) != (hx, hy) and (x, y) not in bad:
            unk = 0
            for dx, dy in DIRS:
                nx, ny = x + dx, y + dy
                if 0 <= nx < 80 and 0 <= ny < 21 and rows[ny][nx] == " ":
                    unk += 1
            if unk and rows[y][x] != "+":
                best = (x, y)
                break
            if rows[y][x] == "+":
                best = (x, y)
                break
        for dx, dy in DIRS:
            nx, ny = x + dx, y + dy
            if (nx, ny) in seen or not (0 <= nx < 80 and 0 <= ny < 21):
                continue
            c = rows[ny][nx]
            cell = o.cell(nx, ny)
            door_open = c in "|-" and cell.color in ("brown", "orange", "yellow")
            if c in WALK or c in LETTERS or door_open:
                if c == "+" and rows[y][x] == "+":
                    continue
                seen[(nx, ny)] = seen[(x, y)] + 1
                dq.append((nx, ny))
    return best


def path_to(game: Game, goal: tuple[int, int]) -> list[tuple[int, int]]:
    o = game.obs
    rows = o.rows()
    start = hero(game)
    par: dict[tuple[int, int], tuple[int, int] | None] = {start: None}
    dq: deque[tuple[int, int]] = deque([start])

    def is_door(x: int, y: int) -> bool:
        c = rows[y][x]
        return c == "+" or (c in "|-" and o.cell(x, y).color in ("brown", "orange", "yellow"))

    while dq:
        cur = dq.popleft()
        if cur == goal:
            break
        x, y = cur
        for dx, dy in DIRS:
            nx, ny = x + dx, y + dy
            if (nx, ny) in par or not (0 <= nx < 80 and 0 <= ny < 21):
                continue
            c = rows[ny][nx]
            if not (c in WALK or c in LETTERS or is_door(nx, ny)):
                continue
            if dx and dy and (is_door(x, y) or is_door(nx, ny)):
                continue
            if c == "+" and (nx, ny) != goal:
                continue
            par[(nx, ny)] = cur
            dq.append((nx, ny))
    if goal not in par:
        return []
    out = []
    c2: tuple[int, int] | None = goal
    while c2 is not None and c2 != start:
        out.append(c2)
        c2 = par[c2]
    out.reverse()
    return out


def walk(game: Game, goal: tuple[int, int], maxsteps: int = 10) -> int:
    path = path_to(game, goal)
    n = 0
    for (x, y) in path[:maxsteps]:
        hx, hy = hero(game)
        if game.obs.rows()[y][x] in LETTERS:
            break
        before = game.obs.stats.hp
        game.keys(DIRS[(x - hx, y - hy)], stop_at_prompt=True)
        if not game.at_command:
            break
        n += 1
        if hero(game) != (x, y):
            break
        if (game.obs.stats.hp or 0) < (before or 0):
            break
    return n


def elbereth(game: Game) -> None:
    from nhsdk import LineNeed
    game.press("E")
    for _ in range(8):
        n = game.need
        if game.at_command:
            break
        if isinstance(n, LineNeed):
            game.type("Elbereth")
        elif isinstance(n, YnNeed):
            if "write with" in n.prompt or "-" in (n.choices or ""):
                game.press("-")
            elif "add to" in n.prompt or "wipe" in n.prompt or "n" in (n.choices or ""):
                game.press("n")
            else:
                print("ELB yn", n.prompt)
                game.press("-")
        elif n is not None and type(n).__name__ == "AckNeed":
            game.ack()
        else:
            print("ELB need", n)
            game.press("-")
    settle(game)


def rest(game: Game, n: int) -> None:
    game.count("s", n)
    settle(game)


def pray(game: Game) -> None:
    game.press("#")
    game.type("pray")
    if isinstance(game.need, YnNeed):
        game.press("y")
    settle(game)


def eat(game: Game) -> bool:
    """Eat a corpse here if there is one, else the food ration. True if ate."""
    from nhsdk import here
    h = here(game)
    txt = h.text or ""
    safe = ("newt", "jackal", "rat", "gnome", "dwarf", "lichen", "hobbit", "acid", "grid", "human", "orc", "kitten", "dog", "goblin", "hill", "gecko", "fox", "coyote", "bat", "elf")
    if "corpse" in txt and "zombie" not in txt and "mummy" not in txt and any(w in txt for w in safe):
        game.press("e")
        if isinstance(game.need, YnNeed):
            game.press("y")
        settle(game)
        return True
    settle(game)
    game.press("e")
    if isinstance(game.need, YnNeed):
        if "d" in (game.need.letters or ""):
            game.select("d")
            settle(game)
            return True
        game.press("n")
    if not game.at_command:
        game.cancel()
    settle(game)
    return False


def main(game: Game) -> None:
    st = load(game)
    if game.at_command:
        game.press("w")
        if isinstance(game.need, YnNeed):
            game.press("a")
        settle(game)
    import os
    tg = os.environ.get("TARGET")
    if tg:
        tx, ty = (int(v) for v in tg.split(","))
        for _ in range(40):
            if not game.at_command:
                settle(game)
            if hero(game) == (tx, ty):
                break
            if walk(game, (tx, ty), 6) == 0:
                nd = game.need
                if isinstance(nd, YnNeed):
                    game.press("y")
                    continue
                break
        print("TARGET done", hero(game), game.obs.stats.time)
        print(game.screen())
        return
    ignore: set[tuple[int, int]] = set()
    bad: set[tuple[int, int]] = set()
    doortry: dict[tuple[int, int], int] = {}
    searched: dict[tuple[int, int], int] = {}
    depth0 = game.obs.stats.depth
    eatok = True
    os_flag = False
    lvl_t = game.obs.stats.time or 0
    elb: dict[tuple[int, int], int] = {}
    lasth: str | None = None
    visited: set[tuple[int, int]] = set()
    lastatk: tuple[int, int] | None = None
    lastatk_t = -99
    nexteat = 0
    try:
        for step in range(MAX_STEPS):
            if not game.at_command:
                r = settle(game)
                if not r.ok:
                    print("PROMPT", r.need)
                    nd = game.need
                    if isinstance(nd, YnNeed) and ("step into" in nd.prompt or "pit" in nd.prompt):
                        game.press("y")
                        settle(game)
                        continue
                    print(game.screen()); print(game.log.last(6))
                    game.cancel()
                    if not game.at_command:
                        break
            s = S(game)
            if s.time >= TURN_STOP:
                print("TURN CAP")
                break
            if s.depth != depth0:
                depth0 = s.depth
                lvl_t = s.time
                ignore.clear(); bad.clear(); doortry.clear(); searched.clear()
                print("NEW LEVEL", s.depth, "T", s.time, "HP", s.hp, s.hp_max, "XL", s.xl)
            visited.add(hero(game))
            if s.hunger != lasth:
                print("HUNGER", s.hunger, "T", s.time)
                lasth = s.hunger
            if s.time - lvl_t > 2500 and not os_flag:
                print('LEVEL TOO LONG', s.time)
                break
            mons = monsters_adjacent(game, ignore)
            # emergencies
            if (s.hp * 7 <= s.hp_max or s.hp <= 5) and s.time - int(st["prayed"]) > 350:
                print("PRAY at", s.hp, s.time)
                st["prayed"] = s.time
                save(st)
                pray(game)
                print(game.log.last(4))
                continue
            if s.hunger in ("Weak", "Fainting") and s.time - int(st["prayed"]) > 500:
                print("PRAY hunger", s.time)
                st["prayed"] = s.time
                save(st)
                pray(game)
                continue
            low = s.hp * 2 < s.hp_max
            if any("deathly sick" in m.text for m in game.log.last(6)) and s.time - int(st["prayed"]) > 100:
                print("FOOD POISON PRAY", s.time)
                st["prayed"] = s.time
                save(st)
                pray(game)
                continue
            if mons and low and not any(game.obs.rows()[m[1]][m[0]] == '@' for m in mons):
                here_ = hero(game)
                if elb.get(here_, -99) > s.time - 8:
                    game.keys("ms")
                    settle(game)
                else:
                    print("ELBERETH at", here_, "HP", s.hp, s.hp_max, "T", s.time)
                    elb[here_] = s.time
                    elbereth(game)
                    print(game.log.last(3))
                continue
            if mons:
                tgt = None
                for m in mons:
                    c = game.obs.rows()[m[1]][m[0]]
                    col = game.obs.cell(m[0], m[1]).color
                    if c == "e" or (c == "F" and col not in ("brightgreen", "magenta")):
                        continue
                    if True:
                        tgt = m
                        break
                if tgt is not None:
                    d = DIRS[(tgt[0] - hero(game)[0], tgt[1] - hero(game)[1])]
                    lastatk = tgt
                    lastatk_t = s.time
                    game.keys(d, stop_at_prompt=True)
                    if isinstance(game.need, YnNeed):
                        game.press("n")
                        ignore.add(tgt)
                    continue
            if (s.hunger != "Satiated" and not mons and lastatk is not None
                    and s.time - lastatk_t < 6 and game.obs.rows()[lastatk[1]][lastatk[0]] == "%"):
                print("go eat fresh corpse", lastatk)
                lx, ly = lastatk
                lastatk = None
                game.press(DIRS[(lx - hero(game)[0], ly - hero(game)[1]) ])
                settle(game)
                eat(game)
                continue
            if s.hunger == "Hungry" and not mons:
                if eatok and s.time >= nexteat:
                    print("EAT at", s.time)
                    if not eat(game):
                        nexteat = s.time + 30
                        print("  nothing to eat")
                    else:
                        continue
            vis = visible_monsters(game)
            if DIVE and s.hp * 10 < s.hp_max * 7 and not vis:
                print("rest at", s.hp, s.hp_max, "T", s.time)
                rest(game, 10)
                continue
            f_none = frontier(game, bad | visited) is None
            # stairs
            if DIVE and game.obs.find(">") and (s.xl + 1 >= s.depth or s.xl >= 8 or (f_none and s.time - lvl_t > 300)):
                r = travel_to(game, ">")
                if r.reason == "arrived":
                    game.press(">")
                    continue
                if r.reason in ("stopped",):
                    continue
            # explore
            f = frontier(game, bad | visited)
            if f is None:
                if bad:
                    print("clearing bad", len(bad), "T", s.time)
                    bad.clear()
                    visited.clear()
                    continue
                hx, hy = hero(game)
                rows = game.obs.rows()
                # dead ends and wall-adjacent cells
                cands: list[tuple[int, tuple[int, int]]] = []
                for y in range(1, 20):
                    for x in range(1, 79):
                        if rows[y][x] not in ".#":
                            continue
                        nwalk = sum(1 for dx, dy in DIRS if rows[y + dy][x + dx] in WALK)
                        nwall = sum(1 for dx, dy in DIRS if rows[y + dy][x + dx] in "|-")
                        blanks = 0
                        for yy in range(max(0, y - 5), min(21, y + 6)):
                            for xx in range(max(0, x - 6), min(80, x + 7)):
                                if rows[yy][xx] == " ":
                                    blanks += 1
                        score = 0
                        if rows[y][x] == "#" and nwalk == 1:
                            score = 150
                        elif rows[y][x] == "." and nwall >= 1:
                            score = blanks // 3 + 4 * nwall
                        elif rows[y][x] == "#":
                            score = blanks // 8
                        score -= 45 * searched.get((x, y), 0)
                        score -= (abs(x - hx) + abs(y - hy)) // 4
                        if score > 0:
                            cands.append((score, (x, y)))
                cands.sort(reverse=True)
                if not cands:
                    searched.clear()
                    game.count("s", 20)
                    settle(game)
                    continue
                tx, ty = cands[0][1]
                print("search spot", (tx, ty), "score", cands[0][0], "T", s.time)
                if (tx, ty) != (hx, hy):
                    travel(game, tx, ty)
                    if hero(game) != (tx, ty):
                        searched[(tx, ty)] = searched.get((tx, ty), 0) + 1
                        continue
                searched[(tx, ty)] = searched.get((tx, ty), 0) + 1
                game.count("s", 22)
                settle(game)
                continue
            fx, fy = f
            print("  go", f, "from", hero(game), "T", s.time)
            if game.obs.rows()[fy][fx] == "+":
                r = travel(game, fx, fy)
                hx, hy = hero(game)
                if max(abs(hx - fx), abs(hy - fy)) == 1 and game.obs.rows()[fy][fx] == "+":
                    doortry[f] = doortry.get(f, 0) + 1
                    if doortry[f] > 6:
                        bad.add(f)
                    elif doortry[f] > 2:
                        game.press("^D")
                        game.press(DIRS[(fx - hx, fy - hy)])
                        settle(game)
                    else:
                        game.press(DIRS[(fx - hx, fy - hy)])
                elif r.reason == "no_progress":
                    if walk(game, f, 12) == 0:
                        bad.add(f)
                continue
            r = travel(game, fx, fy)
            if r.reason in ("no_progress", "not_at_command"):
                if r.reason == "no_progress" and walk(game, f) > 0:
                    continue
                bad.add(f)
    except GameOver:
        print("GAME OVER", game.ending)
        return
    s = S(game)
    print("END step: T", s.time, "Dlvl", s.depth, "HP", s.hp, "/", s.hp_max, "XL", s.xl, "pos", game.obs.hero)
    print(game.screen())
