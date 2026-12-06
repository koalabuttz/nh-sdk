"""dvop2 dive bot: find '>' and go down as fast as possible.

Run: nhsdk run dvop2 bots/dvop2/dive.py
"""

from __future__ import annotations

import heapq
import json
import re
import os
from pathlib import Path

from nhsdk import (Outcome, InvalidAction, RunawayLoop, AckNeed, Fact, Game, GameOver, KeyNeed, LineNeed, MenuNeed,
                   PositionNeed, YnNeed, here, look, travel, travel_to)

STATE = Path(__file__).with_name("state.json")
EVENTS = Path(__file__).with_name("events.log")
MAX_TURN = int(os.environ.get("DV_MAXTURN", "4995"))
MAX_ACTIONS = int(os.environ.get("DV_ACTIONS", "6000"))
XL_MARGIN = int(os.environ.get("DV_XLMARGIN", "3"))
STOP_DEPTH = int(os.environ.get("DV_STOPDEPTH", "99"))

DIRS: dict[tuple[int, int], str] = {
    (-1, 0): "h", (1, 0): "l", (0, -1): "k", (0, 1): "j",
    (-1, -1): "y", (1, -1): "u", (-1, 1): "b", (1, 1): "n",
}
MONSTER = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ@&;:'")
NO_ATTACK = set("e")          # floating eye: never melee
BLOCK = set(" |-}")
Pos = tuple[int, int]


def L(g: Game) -> Outcome:
    o = g.last
    assert o is not None
    return o


def log(msg: str) -> None:
    print(msg)
    with EVENTS.open("a") as f:
        f.write(msg + "\n")


class Bot:
    def __init__(self, game: Game) -> None:
        self.g = game
        st: dict[str, object] = {}
        if STATE.exists():
            st = json.loads(STATE.read_text())
        if st.get("character") != game.character:
            st = {"character": game.character, "last_prayer": -5000,
                  "max_depth": 1}
        self.st = st
        self.depth = -1
        self.visited: set[Pos] = set()
        self.searched: dict[Pos, int] = {}
        self.blocked: set[tuple[Pos, Pos]] = set()
        self.peaceful: dict[Pos, int] = {}
        self.ignore_mon: dict[Pos, int] = {}
        self.downs: set[Pos] = set()
        self.bad_targets: dict[Pos, int] = {}
        self.it = 0
        self.level_turn0 = 0
        self.no_food = False
        self.dwarf_seen: dict[Pos, str] = {}
        self.stuck_it = -100
        self.pet_wait = 0
        self.held_back = False
        self.arrive_by = ""
        self.up_pos: Pos | None = None
        self.invalid = 0
        self.resting = False
        self.on_corridor = False
        self.food_targets: set[Pos] = set()
        self.food_checked: set[Pos] = set()
        self.dwarf_drops: set[Pos] = set()
        self.down_kind: dict[Pos, str] = {}
        self.traps_seen: set[Pos] = set()
        self.holes: set[Pos] = set()
        self.corr: dict[Pos, bool] = {}
        self.down_travel_fail = 0
        self.next_dump = 400
        self.elb_pos: Pos | None = None
        self.rest_hp = 0
        self.mines = False
        self.checked_items: set[Pos] = set()
        self.dig_msgs: list[str] = []
        self.dig_refused = 0
        self.item_targets: set[Pos] = set()

    # ------------------------------------------------------------ prompts
    def handle_need(self) -> bool:
        g = self.g
        for _ in range(50):
            need = g.need
            if need is None:
                return False
            if isinstance(need, KeyNeed) and need.kind == "command":
                return True
            if isinstance(need, AckNeed):
                g.ack()
            elif isinstance(need, YnNeed):
                p = need.prompt
                if "Really attack" in p:
                    h = g.obs.hero
                    log("peaceful prompt: " + p)
                    g.press("n")
                    if h is not None and self.last_target is not None:
                        self.peaceful[self.last_target] = self.it + 40
                elif "Step into" in p or "step onto" in p or "step into" in p:
                    g.press("y")
                elif "possessions identified" in p or "Do you want" in p:
                    g.press("n")
                elif need.choices and "n" in need.choices:
                    log("yn default n: " + p)
                    g.press("n")
                else:
                    log("yn escape: " + p)
                    g.cancel()
            elif isinstance(need, MenuNeed):
                log("menu cancel")
                g.select([]) if need.mode == "none" else g.cancel()
            elif isinstance(need, (LineNeed, PositionNeed)):
                log("line/pos cancel: %s" % (need,))
                g.cancel()
            elif isinstance(need, KeyNeed):
                log("keyneed %s cancel" % need.kind)
                g.cancel()
        return g.need is not None

    # ------------------------------------------------------------ map
    def passable(self, rows: list[str], x: int, y: int) -> bool:
        c = rows[y][x]
        if c in BLOCK:
            if c in "|-":
                return self.g.obs.cell(x, y).color in ("brown", "yellow")
            return False
        return True

    def is_door(self, rows: list[str], x: int, y: int) -> bool:
        c = rows[y][x]
        if c == "+":
            return True
        if c in "|-" and self.g.obs.cell(x, y).color in ("brown", "yellow"):
            return True
        return False

    def cost(self, rows: list[str], x: int, y: int) -> int:
        c = rows[y][x]
        if c == "^":
            return 30
        if c in "0`":
            return 6
        if (x, y) in self.peaceful and self.peaceful[(x, y)] > self.it:
            return 50
        if c in "Fe" and not (self.g.obs.fact(x, y) & (Fact.PET | Fact.STATUE)):
            return 200
        if c in MONSTER and not (self.g.obs.fact(x, y) & Fact.PET):
            return 8
        return 1

    def neighbors(self, rows: list[str], p: Pos) -> list[Pos]:
        out = []
        x, y = p
        door_here = self.is_door(rows, x, y)
        for (dx, dy) in DIRS:
            nx, ny = x + dx, y + dy
            if not (0 <= nx < 80 and 1 <= ny < 21):
                continue
            if not self.passable(rows, nx, ny):
                continue
            if rows[ny][nx] in "eF" and not (self.g.obs.fact(nx, ny) & (Fact.PET | Fact.STATUE)):
                continue
            if dx and dy and (door_here or self.is_door(rows, nx, ny)):
                continue
            if (p, (nx, ny)) in self.blocked:
                continue
            out.append((nx, ny))
        return out

    def dijkstra(self, rows: list[str], start: Pos) -> tuple[dict[Pos, int], dict[Pos, Pos]]:
        dist = {start: 0}
        prev: dict[Pos, Pos] = {}
        pq = [(0, start)]
        while pq:
            d, p = heapq.heappop(pq)
            if d > dist[p]:
                continue
            for q in self.neighbors(rows, p):
                nd = d + self.cost(rows, q[0], q[1])
                if nd < dist.get(q, 1 << 30):
                    dist[q] = nd
                    prev[q] = p
                    heapq.heappush(pq, (nd, q))
        return dist, prev

    def first_step(self, prev: dict[Pos, Pos], start: Pos, goal: Pos) -> Pos:
        p = goal
        while prev.get(p) != start:
            p = prev[p]
        return p

    def frontier(self, rows: list[str], p: Pos) -> bool:
        if p in self.visited:
            return False
        x, y = p
        for (dx, dy) in DIRS:
            nx, ny = x + dx, y + dy
            if 0 <= nx < 80 and 1 <= ny < 21 and rows[ny][nx] == " ":
                return True
        return False

    # ------------------------------------------------------------ actions
    last_target: Pos | None = None

    def step(self, to: Pos) -> bool:
        g = self.g
        h = g.obs.hero
        assert h is not None
        d = DIRS[(to[0] - h[0], to[1] - h[1])]
        self.last_target = to
        g.press(d)
        out = L(g)
        if not g.at_command:
            return True
        txt = out.text
        if "door is closed" in txt or "door is stuck" in txt:
            g.press("o")
            if isinstance(g.need, KeyNeed) and g.need.kind == "direction":
                g.press(d)
            self.handle_need()
            return True
        if "locked" in txt:
            log("locked door at %s, kicking" % (to,))
            self.kick(d)
            return True
        blockmsg = ("diagonal" in txt or "boulder" in txt or "in vain" in txt
                    or "obstacle" in txt or "too much" in txt or "squeeze" in txt
                    or "no hands" in txt or "You can't" in txt)
        if not out.moved and (out.quiet or blockmsg):
            log("step %s->%s blocked: %s [%s:%s] tt=%s turns=%s" % (
                h, to, txt, g.obs.cell(to[0], to[1]).char,
                g.obs.cell(to[0], to[1]).color, out.took_time, out.turns))
            self.blocked.add((h, to))
            return False
        if not out.moved and not out.took_time:
            log("step %s->%s no move: %s tt=%s turns=%s" % (h, to, txt, out.took_time, out.turns))
        if not out.moved and ("boulder" in txt or "in vain" in txt):
            self.blocked.add((h, to))
        return True

    def kick(self, d: str) -> None:
        g = self.g
        g.press("^D")
        if isinstance(g.need, KeyNeed) and g.need.kind == "direction":
            g.press(d)
        self.handle_need()

    def pray(self) -> None:
        g = self.g
        t = g.obs.stats.time or 0
        log("T%d PRAY hp=%s/%s hunger=%s" % (t, g.obs.stats.hp, g.obs.stats.hp_max,
                                         g.obs.stats.hunger))
        c = g.log.cursor
        g.press("#")
        if isinstance(g.need, LineNeed):
            g.type("pray")
        if isinstance(g.need, YnNeed):
            g.press("y")
        self.handle_need()
        self.st["last_prayer"] = t
        said = " / ".join(m.text for m in g.log.since(c))
        log("  " + said)
        if "displeased" in said or "Thou" in said or "smite" in said or "angry" in said:
            self.st["prayer_bad"] = True

    def can_pray(self) -> bool:
        t = self.g.obs.stats.time or 0
        if self.st.get("prayer_bad"):
            return False
        lp = int(str(self.st.get("last_prayer", -5000)))
        if lp < 0:
            return t > 150
        return t - lp > 1000

    def eat(self) -> bool:
        g = self.g
        if self.no_food:
            return False
        g.press("e")
        for _ in range(3):
            need = g.need
            if isinstance(need, YnNeed) and "eat it" in need.prompt:
                g.press("n")
                continue
            break
        need = g.need
        if isinstance(need, YnNeed):
            letters = need.letters or ""
            log("eat prompt: %s letters=%s" % (need.prompt, letters))
            if letters:
                g.press(letters[0])
                self.handle_need()
                log("  ate: " + L(g).text)
                return True
            g.cancel()
            self.no_food = True
            return False
        log("eat: no prompt: " + L(g).text)
        self.no_food = True
        self.handle_need()
        return False

    FOOD = ("food ration", "cram ration", "lembas", "K-ration", "C-ration",
            "apple", "orange", "pear", "melon", "banana", "carrot",
            "fortune cookie", "pancake", "cream pie", "candy bar",
            "slime mold", "meatball", "meat stick", "chunk of meat",
            "royal jelly", "kelp", "eucalyptus", "garlic", "wolfsbane")

    def try_food(self) -> None:
        g = self.g
        r = here(g)
        if not any(f in r.text for f in self.FOOD):
            return
        if "for sale" in r.text or "unpaid" in r.text:
            return
        log("food here: " + r.text.replace("\n", " / "))
        g.press(",")
        if isinstance(g.need, MenuNeed):
            rows = [row for row in g.menu_rows() if row.selectable and
                    any(f in row.text for f in self.FOOD) and "corpse" not in row.text]
            g.select(rows)
        self.handle_need()
        log("  picked: " + L(g).text)
        self.no_food = False

    def choose_down(self, t: int) -> Pos | None:
        if not self.downs:
            return None
        branch = [p for p in self.downs if self.down_kind.get(p) == "branch"]
        main = [p for p in self.downs if p not in branch]
        want_mines = (not self.mines and not self.st.get("pick")
                      and self.depth in (2, 3, 4) and not self.st.get("skip_mines"))
        if want_mines:
            if branch:
                return branch[0]
            if t - self.level_turn0 < 300:
                return None
            return main[0] if main else None
        if main:
            return main[0]
        return branch[0]

    def eat_corpse(self) -> None:
        g = self.g
        bad = ("cockatrice", "chickatrice", "were", "zombie", "mummy",
               "green slime", "Medusa", "bat", "lichen corpse", "kobold")
        g.press("e")
        need = g.need
        if isinstance(need, YnNeed) and "corpse here" in need.prompt and \
                not any(b in need.prompt for b in bad):
            log("eating: " + need.prompt)
            g.press("y")
            self.handle_need()
            log("  -> " + L(g).text)
            return
        if isinstance(need, YnNeed):
            g.press("n")
        if isinstance(g.need, YnNeed):
            g.cancel()
        self.handle_need()

    def adjacent_hostiles(self, rows: list[str], h: Pos) -> list[Pos]:
        out = []
        for (dx, dy) in DIRS:
            x, y = h[0] + dx, h[1] + dy
            if not (0 <= x < 80 and 1 <= y < 21):
                continue
            c = rows[y][x]
            if c not in MONSTER:
                continue
            f = self.g.obs.fact(x, y)
            if f & (Fact.PET | Fact.STATUE | Fact.HERO):
                continue
            if self.peaceful.get((x, y), 0) > self.it:
                continue
            if self.ignore_mon.get((x, y), 0) > self.it:
                continue
            if c in NO_ATTACK:
                continue
            if c == "F" and self.it - self.stuck_it > 3:
                continue
            out.append((x, y))
        return out

    def search_spot(self, rows: list[str], dist: dict[Pos, int]) -> Pos | None:
        """A reachable cell next to rock/wall with much unknown map nearby."""
        best: tuple[float, Pos] | None = None
        for p, d in dist.items():
            x, y = p
            n = self.searched.get(p, 0)
            if n >= 20:
                continue
            c = rows[y][x]
            if p == self.g.obs.hero:
                c = "#" if self.on_corridor else "."
            elif c not in ".#":
                if c in MONSTER or c in "<>{_^}":
                    continue
                c = "#" if self.corr.get(p, False) else "."
            walls = blanks = walk = 0
            for (dx, dy) in DIRS:
                nx, ny = x + dx, y + dy
                if not (0 <= nx < 80 and 1 <= ny < 21):
                    walls += 1
                    continue
                cc = rows[ny][nx]
                if cc in "|-":
                    walls += 1
                elif cc == " ":
                    blanks += 1
                else:
                    walk += 1
            if walls + blanks < 3:
                continue
            # unknown area in a wide window around the cell
            unk = 0
            for yy in range(max(1, y - 5), min(21, y + 6)):
                row = rows[yy]
                for xx in range(max(0, x - 12), min(80, x + 13)):
                    if row[xx] == " ":
                        unk += 1
            score = unk / 10.0
            if c == "#" and walk <= 1:
                score += 25.0
            # searched cells nearby lower the score
            near = 0
            for (q, k) in self.searched.items():
                if abs(q[0] - x) <= 1 and abs(q[1] - y) <= 1:
                    near += k
            score -= near * 1.5 + d * 0.3
            if best is None or score > best[0]:
                best = (score, p)
        return best[1] if best else None

    def read_window(self, key: str) -> str:
        g = self.g
        g.press(key)
        parts: list[str] = []
        for _ in range(10):
            need = g.need
            if isinstance(need, AckNeed):
                parts.append(g.text())
                g.ack()
            elif isinstance(need, MenuNeed):
                parts.append(g.text())
                g.cancel()
            else:
                break
        parts.append(L(g).text)
        self.handle_need()
        return "\n".join(parts)

    def in_mines(self) -> bool:
        txt = self.read_window("^O")
        log("  overview: " + txt.replace("\n", " | ")[:600])
        sec = ""
        for line in txt.splitlines():
            if line and not line.startswith(" "):
                sec = line
            if "you are here" in line.lower():
                return "Mines" in sec
        return False

    def find_pick(self) -> str | None:
        txt = self.read_window("i")
        for line in txt.splitlines():
            m = re.match(r"^([a-zA-Z]) - .*(pick-axe|mattock)", line.strip())
            if m:
                return m.group(1)
        return None

    def try_pickup(self) -> None:
        g = self.g
        r = here(g)
        if "pick-axe" not in r.text and "mattock" not in r.text:
            return
        log("pick-axe here! " + r.text.replace("\n", " / "))
        g.press(",")
        if isinstance(g.need, MenuNeed):
            rows = [row for row in g.menu_rows() if row.selectable and
                    ("pick-axe" in row.text or "mattock" in row.text)]
            g.select(rows[:1])
        self.handle_need()
        self.st["pick"] = self.find_pick()
        log("pick letter: %s" % self.st["pick"])

    def wield_sword(self) -> None:
        g = self.g
        if self.st.get("wield") != "pick":
            return
        g.press("w")
        if isinstance(g.need, YnNeed):
            g.press("a")
        self.handle_need()
        log("wield sword: " + L(g).text)
        self.st["wield"] = "sword"

    def dig_down(self) -> None:
        g = self.g
        self.st["wield"] = "pick"
        letter = str(self.st["pick"])
        c = g.log.cursor
        g.press("a")
        if isinstance(g.need, YnNeed) and g.need.choices is None:
            g.press(letter)
        for _ in range(4):
            need = g.need
            if isinstance(need, AckNeed):
                g.ack()
                continue
            if isinstance(need, YnNeed) and "direction" in need.prompt:
                g.press(">")
                break
            if isinstance(need, KeyNeed) and need.kind != "command":
                g.press(">")
                break
            if isinstance(need, YnNeed):
                log("dig prompt?? " + need.prompt)
                g.press("y")
                continue
            break
        self.handle_need()
        txt = " / ".join(m.text for m in g.log.since(c))
        self.dig_msgs.append(txt)
        if "too hard" in txt or "stairs" in txt or "can't" in txt or "cannot" in txt:
            log("dig refused: " + txt)
            self.dig_refused += 1

    def engrave(self) -> None:
        g = self.g
        c = g.log.cursor
        g.press("E")
        for _ in range(8):
            need = g.need
            if isinstance(need, YnNeed):
                if "write with" in need.prompt:
                    g.press("-")
                elif "add to" in need.prompt:
                    g.press("n")
                elif "erase" in need.prompt.lower() or "wipe" in need.prompt.lower():
                    g.press("y")
                else:
                    log("engrave yn? " + need.prompt)
                    g.press("n")
            elif isinstance(need, LineNeed):
                g.type("Elbereth")
            elif isinstance(need, AckNeed):
                g.ack()
            else:
                break
        self.handle_need()
        log("T%s ENGRAVE hp=%s: %s" % (g.obs.stats.time, g.obs.stats.hp,
                                     " / ".join(m.text for m in g.log.since(c))))

    def dump(self, why: str) -> None:
        log("MAP %s T%s Dlvl %s hero %s" % (why, self.g.obs.stats.time,
                                          self.depth, self.g.obs.hero))
        rows = self.g.obs.rows()
        for i, r in enumerate(rows):
            if r.strip():
                log("%2d %s" % (i, r.rstrip()))
        h = self.g.obs.hero
        if h is None:
            return
        dist, _ = self.dijkstra(rows, h)
        fr = []
        for y in range(1, 21):
            for x in range(80):
                c = rows[y][x]
                if c in " ":
                    continue
                p = (x, y)
                if self.frontier(rows, p) and c not in "|-":
                    fr.append("%s%s%s r=%s b=%d" % (p, c, self.g.obs.cell(x, y).color,
                                                   p in dist, self.bad_targets.get(p, 0)))
                elif c in "|-+" and self.g.obs.cell(x, y).color != "gray":
                    fr.append("door%s%s%s r=%s" % (p, c, self.g.obs.cell(x, y).color, p in dist))
        log("  frontier/doors: " + "; ".join(fr[:40]))

    # ------------------------------------------------------------ main
    def new_level(self, depth: int) -> None:
        t = self.g.obs.stats.time or 0
        self.next_dump = t + 400
        log("T%d arrived Dlvl %d (hp %s/%s xl %s) after %d turns on prev" % (
            t, depth, self.g.obs.stats.hp, self.g.obs.stats.hp_max,
            self.g.obs.stats.xl, t - self.level_turn0))
        self.depth = depth
        self.visited = set()
        self.searched = {}
        self.blocked = set()
        self.peaceful = {}
        self.ignore_mon = {}
        self.downs = set()
        self.dwarf_seen = {}
        self.pet_wait = 0
        self.held_back = False
        self.food_targets = set()
        self.food_checked = set()
        self.down_kind = {}
        self.traps_seen = set()
        self.holes = set()
        self.corr = {}
        self.down_travel_fail = 0
        self.bad_targets = {}
        self.level_turn0 = t
        cols: set[str] = set()
        for y in range(21):
            for x in range(80):
                c = self.g.obs.cell(x, y)
                if c.char in "|-+":
                    cols.add("%s:%s" % (c.char, c.color))
        log("  door/wall colors: %s" % sorted(cols))
        hh = self.g.obs.hero
        self.up_pos = hh if self.arrive_by == ">" else None
        if self.arrive_by == "<" and hh is not None:
            self.downs.add(hh)
            self.down_kind[hh] = "main"
        self.arrive_by = ""
        self.mines = self.in_mines()
        self.checked_items = set()
        self.dig_refused = 0
        log("  mines=%s pick=%s" % (self.mines, self.st.get("pick")))
        md = int(str(self.st.get("max_depth", 1)))
        if depth > md:
            self.st["max_depth"] = depth
        self.save()

    def save(self) -> None:
        STATE.write_text(json.dumps(self.st))

    def tick(self) -> str | None:
        g = self.g
        self.it += 1
        if not self.handle_need():
            return "closed"
        s = g.obs.stats
        t = s.time or 0
        if t >= MAX_TURN:
            return "turn cap"
        depth = s.depth if s.depth is not None else self.depth
        if depth != self.depth:
            self.new_level(depth)
            if depth >= STOP_DEPTH:
                return "stop depth"
        if t >= self.next_dump:
            self.next_dump = t + 400
            self.dump("stuck?")
        h = g.obs.hero
        if h is None:
            g.press(".")
            return None
        self.visited.add(h)
        rows = g.obs.rows()
        self.on_corridor = self.corr.get(h, False)
        for (dx, dy) in DIRS:
            q = (h[0] + dx, h[1] + dy)
            if 0 <= q[0] < 80 and 0 <= q[1] < 21:
                ch = rows[q[1]][q[0]]
                if ch in ".#":
                    self.corr[q] = ch == "#"
        for p in g.obs.find(">"):
            if p not in self.downs:
                self.downs.add(p)
                r = look(g, p[0], p[1])
                log("  '>' at %s: %s" % (p, r.text.replace("\n", " / ")))
                self.down_kind[p] = "branch" if "(branch" in r.text else "main"
        for p in g.obs.find("^"):
            if p not in self.traps_seen:
                self.traps_seen.add(p)
                r = look(g, p[0], p[1])
                log("  '^' at %s: %s" % (p, r.text.replace("\n", " / ")))
                if "trap door" in r.text or "hole" in r.text:
                    self.holes.add(p)
                if "level teleporter" in r.text and depth >= 4:
                    self.holes.add(p)
        hp = s.hp or 0
        hpmax = s.hp_max or 1
        # emergency
        if (hp < 6 or hp * 7 < hpmax) and self.can_pray():
            self.pray()
            return None
        hos0 = self.adjacent_hostiles(rows, h)
        hos_pre = self.adjacent_hostiles(rows, h)
        if hos_pre:
            if hp * 2 < hpmax and h in self.downs:
                log("T%d escaping down at hp %d/%d" % (t, hp, hpmax))
                self.arrive_by = ">"
                g.press(">")
                return None
            if hp * 5 < hpmax * 2 and h == self.up_pos and depth > 1:
                log("T%d escaping UP at hp %d/%d" % (t, hp, hpmax))
                self.arrive_by = "<"
                g.press("<")
                return None
        crowd = len(hos_pre) >= 2 and hp * 5 < hpmax * 3
        if crowd or hp * 2 < hpmax or (self.resting and hp * 4 < hpmax * 3):
            if not self.resting:
                log("T%d low hp %d/%d, resting" % (t, hp, hpmax))
            self.resting = True
            if h in self.downs:
                g.press(">")
                return None
            if hos0 and len(hos0) == 1 and hp * 4 >= hpmax and h != self.elb_pos:
                pass  # a single foe and HP not critical: fight it (below)
            elif h != self.elb_pos and hos0:
                self.engrave()
                self.elb_pos = h
                self.rest_hp = hp
                return None
            if hos0 and h != self.elb_pos:
                pass
            elif hos0 and h == self.elb_pos and hp < self.rest_hp:
                pass  # Elbereth is not working: fight below
            else:
                self.rest_hp = min(self.rest_hp, hp) if h == self.elb_pos else hp
                if hos0:
                    g.keys("ms")
                else:
                    g.count("s", 8)
                    if L(g).quiet:
                        g.keys("ms")
                return None
        else:
            self.resting = False
        if s.hunger in ("Weak", "Fainting", "Fainted"):
            if self.can_pray():
                self.pray()
                return None
            if not hos_pre and self.eat():
                return None
        if s.hunger == "Hungry" and not self.no_food and not hos_pre:
            if self.eat():
                return None
        # dwarves carry picks: attack them even when peaceful
        if not self.st.get("pick") and t < 3500 and hp * 10 >= hpmax * 6:
            for (dx, dy) in DIRS:
                q = (h[0] + dx, h[1] + dy)
                if not (0 <= q[0] < 80 and 1 <= q[1] < 21):
                    continue
                cell = g.obs.cell(q[0], q[1])
                if cell.char == "h" and cell.color in ("red", "blue") and \
                        not (g.obs.fact(q[0], q[1]) & (Fact.PET | Fact.STATUE)):
                    if q not in self.dwarf_seen:
                        r = look(g, q[0], q[1])
                        self.dwarf_seen[q] = r.text
                    if "dwarf" in self.dwarf_seen.get(q, ""):
                        self.wield_sword()
                        c0 = g.log.cursor
                        g.keys("F" + DIRS[(dx, dy)])
                        said = " / ".join(m.text for m in g.log.since(c0))
                        log("T%d F-attack dwarf %s: %s" % (t, q, said[:200]))
                        if "kill" in said or "destroy" in said:
                            self.item_targets.add(q)
                            self.dwarf_drops.add(q)
                        self.dwarf_seen.pop(q, None)
                        return None
        # fight
        hos = self.adjacent_hostiles(rows, h)
        if hos:
            hos.sort(key=lambda p: rows[p[1]][p[0]] == "@")
            tgt = hos[0]
            self.wield_sword()
            self.last_target = tgt
            d = DIRS[(tgt[0] - h[0], tgt[1] - h[1])]
            g.press(d)
            out = L(g)
            if out.quiet:
                self.ignore_mon[tgt] = self.it + 5
            if "cannot escape" in out.text or "stuck to" in out.text:
                self.stuck_it = self.it
            elif any(w in out.text for w in ("You do not owe", "Moreover", "You displace",
                                             "You stop.", "swap places", "doesn't seem to move")):
                log("attack on %s did not fight: %s" % (tgt, out.text.replace("\n", " / ")[:200]))
                self.peaceful[tgt] = self.it + 30
            if "kill the dwarf" in out.text and not self.st.get("pick"):
                log("killed a dwarf at %s" % (tgt,))
                self.item_targets.add(tgt)
                self.dwarf_drops.add(tgt)
            if ("You kill" in out.text or "You destroy" in out.text) and \
                    "zombie" not in out.text and "mummy" not in out.text and \
                    s.hunger is not None and g.at_command:
                self.handle_need()
                if g.at_command and self.step(tgt) and g.obs.hero == tgt:
                    self.eat_corpse()
            return None
        if s.xl is None and self.st.get("pick"):
            # polymorphed (lycanthropy): wait for human form, then dig
            g.count("s", 20)
            if L(g).quiet:
                g.keys("ms")
            return None
        pick = self.st.get("pick") if s.xl is not None else None
        if pick and not self.mines and hp * 10 < hpmax * 8 and t < MAX_TURN - 150 \
                and not self.adjacent_hostiles(rows, h) and self.dig_refused == 0:
            if h != self.elb_pos:
                self.engrave()
                self.elb_pos = h
                return None
            g.count("s", 10)
            if L(g).quiet:
                g.keys("ms")
            return None
        if pick and not self.mines:
            if h in self.downs or rows[h[1]][h[0]] in "<>" or self.dig_refused > 0:
                # step off to a random adjacent floor
                for q in self.neighbors(rows, h):
                    if rows[q[1]][q[0]] in ".#" and q not in self.downs:
                        self.dig_refused = 0
                        self.step(q)
                        return None
            self.dig_down()
            return None
        if pick and self.mines:
            r0 = travel_to(g, "<")
            if r0.reason == "arrived":
                self.arrive_by = "<"
                g.press("<")
                return None
            if r0.reason in ("stopped",):
                return None
            log("can't travel to <: %s" % r0.reason)
        dist0, prev0 = self.dijkstra(rows, h)
        if not pick and t < 3500 and not self.adjacent_hostiles(rows, h) \
                and hp * 10 >= hpmax * 8:
            dw = [p for p in dist0 if 0 < dist0[p] <= 20 and rows[p[1]][p[0]] == "h"
                  and g.obs.cell(p[0], p[1]).color in ("red", "blue")
                  and not (g.obs.fact(p[0], p[1]) & (Fact.PET | Fact.STATUE))]
            if dw:
                goal = min(dw, key=lambda p: dist0[p])
                nxt = self.first_step(prev0, h, goal)
                if nxt != goal:
                    self.step(nxt)
                    return None
        if h in self.food_targets:
            self.food_targets.discard(h)
            self.try_food()
            return None
        foods = [p for p in g.obs.find("%") if p in dist0 and p not in self.food_checked
                 and dist0[p] <= 6]
        if foods and not self.adjacent_hostiles(rows, h):
            goal = min(foods, key=lambda p: dist0[p])
            self.food_checked.add(goal)
            self.food_targets.add(goal)
            self.step(self.first_step(prev0, h, goal))
            return None
        if not pick:
            if h in self.item_targets:
                self.item_targets.discard(h)
                self.checked_items.add(h)
                self.try_pickup()
                return None
            items = [p for p in self.dwarf_drops if p in dist0 and p not in self.checked_items]
            if self.mines:
                items += [p for p in g.obs.find("(") if p in dist0 and p not in self.checked_items
                          and dist0[p] < 12]
            if items:
                goal = min(items, key=lambda p: dist0[p])
                self.item_targets.add(goal)
                self.step(self.first_step(prev0, h, goal))
                return None
        # stairs
        target = self.choose_down(t)
        xl = s.xl or 1
        if target is not None and depth > xl + XL_MARGIN and t < 3500 \
                and t - self.level_turn0 < 800:
            # too deep for our level: explore this level first (XP, food)
            if any(self.frontier(rows, p) for p in dist0 if p != h):
                if not self.held_back:
                    log("T%d holding back on Dlvl %d at XL %d" % (t, depth, xl))
                    self.held_back = True
                target = None
        if target is not None and h == target:
            if hp * 10 < hpmax * 9 and t < MAX_TURN - 300:
                # rest on the stairs: we can escape down at any time
                g.count("s", 10)
                if L(g).quiet:
                    g.keys("ms")
                return None
            pets = g.obs.where(Fact.PET)
            if pets and self.pet_wait < 40 and t < MAX_TURN - 300 and \
                    not any(max(abs(p[0] - h[0]), abs(p[1] - h[1])) <= 1 for p in pets):
                self.pet_wait += 1
                g.count("s", 2)
                if L(g).quiet:
                    g.keys("ms")
                return None
            c = g.log.cursor
            self.arrive_by = ">"
            log("T%d descending; pet adjacent=%s waited=%d" % (t, bool(pets), self.pet_wait))
            g.press(">")
            if g.obs.stats.depth == depth:
                log("'>' failed at %s: %s" % (h, " / ".join(m.text for m in g.log.since(c))))
                self.downs.discard(h)
            return None
        dist, prev = self.dijkstra(rows, h)
        hl = [p for p in self.holes if p in dist and p != h]
        if hl:
            goal = min(hl, key=lambda p: dist[p])
            log("going to hole %s" % (goal,))
            self.step(self.first_step(prev, h, goal))
            return None
        if target is not None:
            if self.down_travel_fail < 4:
                r1 = travel(g, target[0], target[1])
                if r1.reason == "arrived":
                    return None
                if r1.reason == "stopped":
                    return None
                self.down_travel_fail += 1
                log("travel to > %s: %s" % (target, r1.reason))
            if target in dist:
                self.step(self.first_step(prev, h, target))
                return None
        # explore
        best: Pos | None = None
        bd = 1 << 30
        for p, dd in dist.items():
            if dd < bd and p != h and self.bad_targets.get(p, 0) < 3 and self.frontier(rows, p):
                best, bd = p, dd
        if best is not None:
            nxt = self.first_step(prev, h, best)
            if not self.step(nxt):
                self.bad_targets[best] = self.bad_targets.get(best, 0) + 1
            return None
        # search
        spot = self.search_spot(rows, dist)
        if spot is None or spot == h:
            n = 10
            log("T%d search at %s (spot %s, prior %d)" % (t, h, spot, self.searched.get(h, 0)))
            g.count("s", n)
            if L(g).quiet:
                g.keys("ms")
            self.searched[h] = self.searched.get(h, 0) + n
            if spot is None and self.searched[h] > 60:
                # reset search counts
                self.searched = {}
            return None
        nxt = self.first_step(prev, h, spot)
        self.step(nxt)
        return None


def main(game: Game) -> None:
    bot = Bot(game)
    if not bot.st.get("autopickup_off") and game.at_command:
        game.press("@")
        txt = L(game).text
        log("toggle autopickup: " + txt)
        if "ON" in txt:
            game.press("@")
            log("toggle autopickup: " + L(game).text)
        bot.st["autopickup_off"] = True
    reason: str = "actions"
    try:
        for _ in range(MAX_ACTIONS):
            try:
                r = bot.tick()
            except InvalidAction as e:
                log("InvalidAction %s; need=%s" % (e, game.need))
                bad = getattr(bot, "invalid", 0) + 1
                bot.invalid = bad
                if bad > 30:
                    raise
                if game.need is not None and not game.at_command:
                    game.cancel()
                continue
            if r is not None:
                reason = r
                break
    except GameOver:
        reason = "game over"
    except RunawayLoop as e:
        reason = "runaway: %s" % e
    finally:
        bot.save()
    s = game.obs.stats
    with Path(__file__).with_name("messages.log").open("a") as f:
        for m in game.log:
            f.write("T%s %s\n" % (m.turn, m.text))
    try:
        bot.dump("end")
    except Exception:
        pass
    log("END reason=%s T=%s Dlvl=%s hp=%s/%s xl=%s max_depth=%s" % (
        reason, s.time, s.depth, s.hp, s.hp_max, s.xl, bot.st.get("max_depth")))
    if game.ending:
        log("ENDING: %s" % (game.ending,))
    print(game.screen())
