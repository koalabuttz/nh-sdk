"""Explorer/fighter. Edit BUDGET / DEPTH policy and rerun."""
import re
from collections import deque
from nhsdk import Game, YnNeed, Fact, settle, travel, travel_to

BUDGET = 400
NODOWN = False          # loop iterations per run
DIRS = {(-1, 0): "h", (1, 0): "l", (0, -1): "k", (0, 1): "j",
        (-1, -1): "y", (1, -1): "u", (-1, 1): "b", (1, 1): "n"}
PASSABLE = set(".#<>{_+|-^\"")
MONS = set("IabcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ&:;'")
ignore: set[tuple[int, int]] = set()
failed: set[tuple[int, int]] = set()
dead: set[tuple[int, int]] = set()
tries: dict[tuple[int, int], int] = {}


def adj_hostiles(game: Game) -> list[tuple[int, int]]:
    rows = game.obs.rows()
    hx, hy = game.obs.hero or (0, 0)
    out = []
    for dx, dy in DIRS:
        x, y = hx + dx, hy + dy
        if not (0 <= y < len(rows) and 0 <= x < 80):
            continue
        f = game.obs.fact(x, y)
        if rows[y][x] in MONS and not (f & (Fact.PET | Fact.STATUE)) and (x, y) not in ignore:
            out.append((x, y))
    return out


def answer_prompt(game: Game) -> None:
    n = game.need
    if isinstance(n, YnNeed):
        if "attack" in n.prompt.lower():
            game.press("n")
        elif n.choices and "n" in n.choices and "ynq" in n.choices:
            print("PROMPT", n.prompt)
            game.press("n")
        else:
            print("PROMPT", n.prompt)
            game.cancel()


def frontier(game: Game) -> tuple[int, int] | None:
    rows = game.obs.rows()
    hero = game.obs.hero
    if hero is None:
        return None
    seen = {hero}
    q = deque([hero])
    while q:
        x, y = q.popleft()
        for dx, dy in DIRS:
            nx, ny = x + dx, y + dy
            if not (0 <= nx < 80 and 0 <= ny < len(rows)) or (nx, ny) in seen:
                continue
            c = rows[ny][nx]
            if c in PASSABLE or c in MONS or c in "$)[(%*?!/=0":
                seen.add((nx, ny))
                q.append((nx, ny))
                if (nx, ny) not in failed and c in ".#+" :
                    unknown = 0
                    for ddx, ddy in DIRS:
                        ax, ay = nx + ddx, ny + ddy
                        if 0 <= ax < 80 and 1 <= ay < len(rows) and rows[ay][ax] == " ":
                            unknown += 1
                    if unknown >= 2 and (c != "." or unknown >= 3):
                        return (nx, ny)
    return None


searched: dict[tuple[int, int], int] = {}


def dead_end(game: Game) -> tuple[int, int] | None:
    rows = game.obs.rows()
    hero = game.obs.hero
    if hero is None:
        return None
    best = None
    bd = 999
    for y in range(1, len(rows) - 1):
        for x in range(1, 79):
            if rows[y][x] != "#" or searched.get((x, y), 0) >= 3:
                continue
            n = 0
            for dx, dy in DIRS:
                if rows[y + dy][x + dx] in PASSABLE or rows[y + dy][x + dx] == "`":
                    n += 1
            if n <= 1:
                d = max(abs(x - hero[0]), abs(y - hero[1]))
                if d < bd:
                    bd, best = d, (x, y)
    return best


def inv_letter(game: Game, pat: str) -> str | None:
    game.press("i")
    t = game.text() if not game.at_command else ""
    game.ack() if not game.at_command else None
    m = re.search(r"(\w) - [^\n]*" + pat, t)
    return m.group(1) if m else None


def pray(game: Game) -> None:
    game.press("#")
    game.type("pray")
    if isinstance(game.need, YnNeed):
        game.press("y")
    settle(game)
    print("PRAYED T", game.obs.stats.time)


import os
PF = "bots/b3sn2/pray.txt"
prayed_at = int(open(PF).read()) if os.path.exists(PF) else -9999


def save_pray(t: int) -> None:
    open(PF, "w").write(str(t))


kills: list[tuple[int, int, int]] = []   # x, y, turn



def main(game: Game) -> None:
    global prayed_at
    if not game.at_command and not isinstance(game.need, YnNeed):
        game.cancel()
    settle(game)
    for it in range(BUDGET):
        if game.closed:
            return
        if not game.at_command:
            r = settle(game)
            if not r.ok:
                answer_prompt(game)
                continue
        st = game.obs.stats
        hp, mhp, t = st.hp or 1, st.hp_max or 1, st.time or 0
        hostile = adj_hostiles(game)
        # emergencies
        if "were" in (st.title or "").lower() and t - prayed_at > 1000:
            pray(game)
            prayed_at = t
            save_pray(t)
            continue
        if (hp < mhp / 7 or hp < 6) and t - prayed_at > 1000 and t > 200:
            pray(game)
            prayed_at = t
            save_pray(t)
            continue
        if st.hunger in ("Weak", "Fainting") and t - prayed_at > 900:
            pray(game)
            prayed_at = t
            save_pray(t)
            continue
        if hostile:
            x, y = hostile[0]
            hx, hy = game.obs.hero or (0, 0)
            if game.obs.rows()[y][x] in "dr:G":
                kills.append((x, y, t))
            game.press(DIRS[(x - hx, y - hy)])
            if isinstance(game.need, YnNeed) and "attack" in game.need.prompt.lower():
                game.press("n")
                ignore.add((x, y))
            continue
        ignore.clear()
        kills[:] = [k for k in kills if t - k[2] < 40]
        if st.hunger != "Satiated" and kills:
            rows0 = game.obs.rows()
            for kx, ky, kt in list(kills):
                if rows0[ky][kx] == "%":
                    if game.obs.hero != (kx, ky):
                        travel(game, kx, ky)
                    if game.obs.hero == (kx, ky):
                        game.press("e")
                        print("EAT?", game.need)
                        if isinstance(game.need, YnNeed):
                            game.press("y")
                        settle(game)
                        print("ATE T", game.obs.stats.time, game.obs.stats.hunger)
                        kills.remove((kx, ky, kt))
                    break
            else:
                kills.clear()
            continue
        # navigation
        depth = st.depth or 1
        xl = st.xl or 1
        want_down = not NODOWN and depth <= xl + 5 and hp >= mhp * 0.6
        if hp < mhp * 0.6:
            game.count("s", 10)
            if game.last is not None and any(re.search("engulf|swallow|moisture", m.text) for m in game.last.messages):
                for k in "hhhh":
                    game.press("F")
                    game.press(k)
                    settle(game)
            continue
        if want_down:
            r = travel_to(game, ">")
            if r.reason == "arrived":
                game.press(">")
                failed.clear()
                print("DESCEND to", game.obs.stats.depth, "T", game.obs.stats.time)
                continue
            if r.reason in ("stopped",):
                continue
        rows = game.obs.rows()
        hx, hy = game.obs.hero or (0, 0)
        door = None
        for (dx, dy), k in DIRS.items():
            if dx and dy:
                continue
            if 0 <= hy + dy < len(rows) and 0 <= hx + dx < 80 and rows[hy + dy][hx + dx] == "+" and (hx + dx, hy + dy) not in dead:
                door = (dx, dy, k)
        if door is not None:
            dx, dy, k = door
            tries[(hx + dx, hy + dy)] = tries.get((hx + dx, hy + dy), 0) + 1
            if tries[(hx + dx, hy + dy)] > 12:
                dead.add((hx + dx, hy + dy))
            else:
                game.press(k)
                if game.last is not None and any("locked" in m.text.lower() for m in game.last.messages):
                    game.press("^D")
                    game.press(k)
                settle(game)
            continue
        f = frontier(game)
        if f is not None:
            r = travel(game, *f)
            if r.reason in ("arrived", "no_progress"):
                failed.add(f)
            continue
        # nothing to explore: if no > known, search
        r = travel_to(game, ">")
        if r.reason == "arrived":
            game.press(">")
            failed.clear()
            continue
        de = dead_end(game)
        if de is not None:
            r = travel(game, *de)
            if r.reason == "arrived":
                searched[de] = searched.get(de, 0) + 1
                game.count("s", 15)
            elif r.reason == "no_progress":
                searched[de] = 9
            continue
        game.count("s", 15)
    print(game.screen())
    print("depth", game.obs.stats.depth, "xl", game.obs.stats.xl, "hp", game.obs.stats.hp, game.obs.stats.hp_max, "T", game.obs.stats.time)
