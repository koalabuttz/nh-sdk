from __future__ import annotations

from collections import deque

from nhsdk import Fact, Game, KeyNeed, MenuNeed, YnNeed, here, settle, travel, travel_to

DIRS: dict[tuple[int, int], str] = {
    (-1, 0): "h", (1, 0): "l", (0, -1): "k", (0, 1): "j",
    (-1, -1): "y", (1, -1): "u", (-1, 1): "b", (1, 1): "n",
}
PASS = set(".#<>{_")


class Bot:
    def __init__(self, game: Game) -> None:
        self.g = game
        self.visited: set[tuple[int, int]] = set()
        self.bad: dict[tuple[int, int], int] = {}
        self.depth = game.obs.stats.depth or 1
        self.prayed = False
        self.rests = 0
        self.checked: set[tuple[int, int]] = set()
        self.ignore: set[tuple[int, int]] = set()
        self.hits: dict[tuple[int, int], int] = {}
        self.errs = 0
        self.t0 = 0
        self.lastkill: tuple[int, int, str, int] | None = None
        self.lasteat = -999
        self.prayed2 = False
        self.searched: dict[tuple[int, int], int] = {}
        self.verbose = False
        self.kinds: dict[str, int] = {}
        self.log: list[str] = []

    def need_xl(self, depth: int) -> int:
        return max(1, (depth + 1) // 2)

    def hero(self) -> tuple[int, int]:
        h = self.g.obs.hero
        return h if h is not None else (0, 0)

    def clear(self) -> bool:
        g = self.g
        for _ in range(20):
            if isinstance(g.need, KeyNeed) and g.need.kind == "command":
                return True
            if isinstance(g.need, YnNeed):
                g.press("n") if "n" in (g.need.choices or "n") else g.cancel()
                continue
            r = settle(g)
            if not r.ok:
                g.cancel()
        return isinstance(g.need, KeyNeed)

    def is_door(self, x: int, y: int, ch: str) -> bool:
        if ch == "+":
            rr = self.g.obs.rows()
            def w(xx: int, yy: int) -> bool:
                return 0 <= xx < 80 and 0 <= yy < 21 and rr[yy][xx] in "|-+ "
            return (w(x - 1, y) and w(x + 1, y)) or (w(x, y - 1) and w(x, y + 1))
        if ch in "|-":
            c = self.g.obs.cell(x, y).color
            return str(c) not in ("gray", "grey", "white", "none")
        return False

    def monsters_adjacent(self) -> list[tuple[int, int]]:
        g = self.g
        hx, hy = self.hero()
        rows = g.obs.rows()
        pets = set(g.obs.where(Fact.PET)) | set(g.obs.where(Fact.STATUE)) | self.ignore
        out = []
        for (dx, dy) in DIRS:
            x, y = hx + dx, hy + dy
            if 0 <= x < 80 and 0 <= y < 21:
                ch = rows[y][x]
                if (ch.isalpha() or ch in "&:;~'") and ch != "e" and (x, y) not in pets:
                    out.append((x, y))
        return out

    def fight(self) -> bool:
        g = self.g
        mons = self.monsters_adjacent()
        if not mons:
            return False
        hx, hy = self.hero()
        x, y = mons[0]
        self.hits[(x, y)] = self.hits.get((x, y), 0) + 1
        if self.hits[(x, y)] > 25:
            self.ignore.add((x, y))
        self.lastkill = (x, y, g.obs.rows()[y][x], g.obs.stats.time or 0)
        g.press(DIRS[(x - hx, y - hy)])
        if isinstance(g.need, YnNeed):  # peaceful?
            g.press("n")
            self.bad[(x, y)] = 99
            return False
        self.clear()
        return True

    def pray(self) -> None:
        g = self.g
        g.press("#")
        g.type("pray")
        if isinstance(g.need, YnNeed):
            g.press("y")
        settle(g)
        self.prayed = True
        self.log.append("prayed T%d" % (g.obs.stats.time or 0))

    def frontier(self) -> tuple[int, int] | None:
        g = self.g
        rows = g.obs.rows()
        hx, hy = self.hero()
        seen = {(hx, hy): 0}
        q: deque[tuple[int, int]] = deque([(hx, hy)])
        while q:
            cx, cy = q.popleft()
            ch = rows[cy][cx]
            if (cx, cy) != (hx, hy) and (cx, cy) not in self.visited and self.bad.get((cx, cy), 0) < 3:
                if ch == "#" or ch.isalpha() or self.is_door(cx, cy, ch):
                    return (cx, cy)
                if ch == ".":
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        nx, ny = cx + dx, cy + dy
                        if 0 <= nx < 80 and 0 <= ny < 21 and rows[ny][nx] == " ":
                            return (cx, cy)
            if ch == "+" and self.is_door(cx, cy, ch):
                continue
            for dx, dy in DIRS:
                nx, ny = cx + dx, cy + dy
                if not (0 <= nx < 80 and 0 <= ny < 21) or (nx, ny) in seen:
                    continue
                c2 = rows[ny][nx]
                if c2 in PASS or c2.isalpha() or c2 in "I@:;'%)[(!?/=\"*$0`^" or self.is_door(nx, ny, c2):
                    seen[(nx, ny)] = seen[(cx, cy)] + 1
                    q.append((nx, ny))
        return None

    def getfood(self, x: int, y: int) -> bool:
        g = self.g
        r = travel(g, x, y)
        if self.hero() != (x, y):
            return False
        h = here(g)
        t = h.text.lower()
        self.log.append("look %s" % t.replace("\n", " ")[:60])
        keys = ("food ration", "cram", "lembas", "slime mold", "tripe", "pancake", "fortune", "candy", "apple", "orange", "melon", "banana", "carrot", "egg", "tin", "sandwich", "meatball", "meat stick", "huge chunk", "pear", "kelp", "wafer")
        if "for sale" in t:
            return False
        if "corpse" in t and not any(k in t for k in keys):
            return False
        if not any(k in t for k in keys):
            return False
        g.press(",")
        if isinstance(g.need, MenuNeed):
            ids = [row.text for row in g.menu_rows() if row.selectable and any(k in row.text.lower() for k in keys)]
            if ids:
                g.select(ids)
            else:
                g.cancel()
        self.clear()
        self.log.append("picked food")
        return True

    def path(self, target: tuple[int, int]) -> list[tuple[int, int]]:
        rows = self.g.obs.rows()
        hero = self.hero()
        par: dict[tuple[int, int], tuple[int, int]] = {}
        q: deque[tuple[int, int]] = deque([hero])
        seen = {hero}
        while q:
            c = q.popleft()
            if c == target:
                break
            for dx, dy in DIRS:
                n = (c[0] + dx, c[1] + dy)
                if not (0 <= n[0] < 80 and 0 <= n[1] < 21) or n in seen:
                    continue
                ch = rows[n[1]][n[0]]
                if ch in PASS or ch.isalpha() or ch in "I@:;'%)[(!?/=\"*$0`^" or self.is_door(n[0], n[1], ch):
                    if dx != 0 and dy != 0 and (self.is_door(c[0], c[1], rows[c[1]][c[0]]) or self.is_door(n[0], n[1], ch)):
                        continue
                    seen.add(n)
                    par[n] = c
                    q.append(n)
        if target not in par:
            return []
        out = [target]
        while par[out[-1]] != hero:
            out.append(par[out[-1]])
        out.reverse()
        return out

    def walk(self, target: tuple[int, int], n: int = 6) -> bool:
        g = self.g
        moved = False
        for _ in range(n):
            p = self.path(target)
            if not p:
                return moved
            hx, hy = self.hero()
            nx, ny = p[0]
            ch = g.obs.rows()[ny][nx]
            k = DIRS[(nx - hx, ny - hy)]
            if ch == "e":
                return moved
            if ch == "I":
                g.press("F")
                g.press(k)
            elif ch.isalpha() or ch == "@":
                g.press(k)
                if isinstance(g.need, YnNeed):
                    g.press("n")
                    return moved
            else:
                g.press(k)
            self.clear()
            if self.hero() == (hx, hy):
                if g.obs.rows()[ny][nx] == "+":
                    continue
                return moved
            moved = True
            if self.hero() == target:
                return True
            if self.monsters_adjacent():
                return moved
        return moved

    def search_spot(self) -> str:
        g = self.g
        rows = g.obs.rows()
        hx, hy = self.hero()
        best: tuple[int, int] | None = None
        bestd = 10**9
        for y in range(21):
            for x in range(80):
                if rows[y][x] not in "#.":
                    continue
                if self.searched.get((x, y), 0) >= 2:
                    continue
                n = 0
                blank = 0
                for dx, dy in DIRS:
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < 80 and 0 <= ny < 21:
                        if rows[ny][nx] in PASS:
                            n += 1
                        if rows[ny][nx] == " ":
                            blank += 1
                if rows[y][x] == "#" and n <= 1:
                    score = 0
                elif rows[y][x] == ".":
                    cnt = 0
                    for dx, dy in DIRS:
                        wx, wy = x + dx, y + dy
                        ox, oy = x + 2 * dx, y + 2 * dy
                        if 0 <= wx < 80 and 0 <= wy < 21 and rows[wy][wx] in "|-":
                            if 0 <= ox < 80 and 0 <= oy < 21 and rows[oy][ox] == " ":
                                cnt += 1
                    if cnt == 0:
                        continue
                    score = 12 - 5 * cnt
                else:
                    continue
                d = abs(x - hx) + abs(y - hy) + score
                if d < bestd:
                    bestd = d
                    best = (x, y)
        if best is None:
            self.searched.clear()
            g.count("s", 10)
            self.clear()
            return "search0"
        if (hx, hy) != best:
            r = travel(g, best[0], best[1])
            if r.reason != "arrived":
                self.searched[best] = self.searched.get(best, 0) + 1
                return "tosearch"
        self.searched[best] = self.searched.get(best, 0) + 1
        g.count("s", 12)
        self.clear()
        return "search"

    def open_adjacent_door(self) -> bool:
        g = self.g
        hx, hy = self.hero()
        rows = g.obs.rows()
        for (dx, dy) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            x, y = hx + dx, hy + dy
            if 0 <= x < 80 and 0 <= y < 21 and rows[y][x] == "+" and self.is_door(x, y, "+"):
                for _ in range(6):
                    g.press(DIRS[(dx, dy)])
                    self.clear()
                    msgs = " ".join(str(m) for m in (g.last.messages if g.last else ()))
                    if "locked" in msgs.lower() or "WHAMM" in msgs:
                        g.press("^D")
                        g.press(DIRS[(dx, dy)])
                        self.clear()
                    if g.obs.rows()[y][x] != "+":
                        return True
                self.bad[(x, y)] = 99
                return True
        return False

    def step(self) -> str:
        g = self.g
        if not self.clear():
            return "stuck"
        st = g.obs.stats
        sdepth = st.depth or 1
        shp = st.hp or 1
        shpmax = st.hp_max or 1
        stime = st.time or 0
        if sdepth != self.depth:
            self.depth = sdepth
            self.visited.clear()
            self.bad.clear()
            self.ignore.clear()
            self.checked.clear()
            self.hits.clear()
            self.rests = 0
            self.t0 = stime
            self.log.append("Dlvl %d T%d HP%d XL%d" % (sdepth, stime, shp, st.xl or 0))
        if (shp * 7 <= shpmax or shp < 6) and not self.prayed and stime > 150:
            self.pray()
            return "prayed"
        if shp * 2 < shpmax and self.monsters_adjacent():
            stairs = [(x, y) for y in range(21) for x in range(80) if g.obs.rows()[y][x] == ">"]
            if stairs:
                tx, ty = stairs[0]
                self.walk((tx, ty), 25)
                if self.hero() == (tx, ty):
                    g.press(">")
                    self.clear()
                    self.log.append("fled down")
                    return "flee"
        if self.fight():
            return "fight"
        if st.hunger in ("Weak", "Fainting") and not self.prayed2 and stime > 300:
            self.pray()
            self.prayed2 = True
            return "prayhunger"
        if st.hunger is not None and st.hunger != "Satiated" and stime - self.lasteat > 150:
            self.lasteat = stime
            eat(g)
            self.log.append("ate T%d" % stime)
            return "eat"
        lk = self.lastkill
        if lk is not None and stime - lk[3] < 40:
            if g.obs.rows()[lk[1]][lk[0]] == "%" and lk[2] in "dfrGoYuqhbz:" and stime > 500 and stime - self.lasteat > 100:
                r0 = travel(g, lk[0], lk[1]) if self.hero() != (lk[0], lk[1]) else None
                if self.hero() == (lk[0], lk[1]):
                    self.lasteat = stime
                    eat(g)
                    self.log.append("ate corpse %s T%d" % (lk[2], stime))
                    self.lastkill = None
                    return "corpse"
        rows = g.obs.rows()
        hero = self.hero()
        if stime > 150 and not self.monsters_adjacent():
            for fy in range(21):
                for fx in range(80):
                    if rows[fy][fx] == "%" and (fx, fy) not in self.checked and abs(fx - hero[0]) + abs(fy - hero[1]) <= 14:
                        self.checked.add((fx, fy))
                        if self.getfood(fx, fy):
                            return "gotfood"
        if shp * 10 < shpmax * 7 and self.rests < 20:
            self.rests += 1
            g.count("s", 20)
            self.clear()
            return "rest"
        hero = self.hero()
        self.visited.add(hero)
        rows = g.obs.rows()
        xl = st.xl or 1
        want = xl >= self.need_xl(sdepth) or stime - self.t0 > 400
        if not want and self.frontier() is None:
            want = True
        if want and shp * 10 < shpmax * 8 and self.rests < 20:
            self.rests += 1
            g.count("s", 20)
            self.clear()
            return "rest"
        if want:
            r = travel_to(g, ">")
            if r.reason == "arrived":
                g.press(">")
                self.clear()
                return "descended"
            if r.reason in ("stopped",):
                return "traveling"
            if r.reason == "not_found":
                pass
            elif r.reason == "no_progress":
                pass
        if self.open_adjacent_door():
            return "door"
        f = self.frontier()
        if f is None and self.verbose:
            print(g.screen())
        if f is None:
            return self.search_spot()
        r2 = travel(g, f[0], f[1])
        if self.verbose:
            print("frontier", f, rows[f[1]][f[0]], r2.reason, self.hero())
        if r2.reason == "arrived":
            self.visited.add(f)
        elif self.hero() == hero:
            if not self.walk(f):
                self.bad[f] = self.bad.get(f, 0) + 1
        return "explore"


def run(game: Game, until_turn: int, max_depth: int = 99, max_steps: int = 400, verbose: bool = False) -> Bot:
    b = Bot(game)
    b.verbose = verbose
    for _ in range(max_steps):
        if (game.obs.stats.time or 0) >= until_turn or (game.obs.stats.depth or 1) >= max_depth:
            break
        try:
            k = b.step()
            b.kinds[k] = b.kinds.get(k, 0) + 1
        except Exception as e:  # noqa
            b.log.append("EXC %r" % (e,))
            if "GameOver" in type(e).__name__ or "closed" in str(e):
                break
            b.errs += 1
            if b.errs > 10:
                break
            try:
                game.cancel()
            except Exception:
                pass
    st = game.obs.stats
    print("\n".join(b.log))
    print(b.kinds)
    print("END depth", st.depth, "HP", st.hp, st.hp_max, "XL", st.xl, "T", st.time)
    return b


def eat(game: Game) -> str:
    game.press("e")
    out = str(game.need)
    if isinstance(game.need, YnNeed) and "eat it" in (game.need.prompt or ""):
        game.press("y")
    elif isinstance(game.need, YnNeed):
        letters = game.need.letters
        out += " letters=%s" % (letters,)
        if letters:
            game.press(letters[0])
    elif isinstance(game.need, YnNeed):
        pass
    for _ in range(8):
        if isinstance(game.need, KeyNeed) and game.need.kind == "command":
            break
        r = settle(game)
        if not r.ok:
            game.cancel()
    return out
