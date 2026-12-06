"""scop2 diver: explore each level for '>', fight what is adjacent, descend.

Run: nhsdk run scop2 bots/scop2/dive.py
Config in dive.json next to this file: {"max_actions": N, "turn_cap": T}
"""
from __future__ import annotations

import json
import re
import time
from collections import deque
from pathlib import Path
from typing import Any

from nhsdk import (AckNeed, Fact, Game, GameOver, KeyNeed, LineNeed, MenuNeed,
                   PositionNeed, YnNeed, look, settle, travel)

HERE = Path(__file__).parent
STATE = HERE / "state.json"
CONF = HERE / "dive.json"

DIRS: dict[tuple[int, int], str] = {
    (-1, 0): "h", (1, 0): "l", (0, -1): "k", (0, 1): "j",
    (-1, -1): "y", (1, -1): "u", (-1, 1): "b", (1, 1): "n",
}
MONSTER_EXTRA = set("@&;:'~")
OBJ = set(")[%?/=!(\"*$`")
FOODS = ("food ration", "cram ration", "lembas", "fortune cookie", "apple",
         "carrot", "pancake", "egg", "candy bar", "melon", "orange", "pear",
         "banana", "kelp", "slime mold", "royal jelly", "C-ration",
         "K-ration")

Pos = tuple[int, int]
FOOD_RE = re.compile(r"\b(" + "|".join(re.escape(f.lower()) for f in FOODS) + r")s?\b")
SAFE_CORPSES = {"jackal", "coyote", "fox", "newt", "sewer rat", "giant rat",
                "gecko", "iguana", "lichen", "rothe", "gnome", "gnome lord",
                "dwarf", "hobbit", "hill orc", "Mordor orc", "Uruk-hai",
                "goblin", "hobgoblin", "giant beetle", "acid blob",
                "floating eye", "werejackal", "jaguar", "lynx", "panther",
                "pony", "horse", "wolf", "warg", "dingo", "large dog",
                "gnome king", "dwarf lord", "orc", "hill giant", "baby crocodile",
                "crocodile", "giant", "leprechaun", "rock piercer", "giant mimic",
                "large mimic", "small mimic", "bugbear", "gnoll", "winter wolf cub",
                "white unicorn", "gray unicorn", "black unicorn", "ape", "owlbear",
                "yeti", "monkey", "carnivorous ape", "kobold zombie"} - {"werejackal", "kobold zombie"}


def log(msg: str) -> None:
    print(msg, flush=True)
    with open(HERE / "trace.txt", "a") as f:
        f.write("## " + msg + "\n")


class Bot:
    def __init__(self, game: Game, conf: dict[str, Any]) -> None:
        self.g = game
        self.conf = conf
        st: dict[str, Any] = {}
        if STATE.exists():
            st = json.loads(STATE.read_text())
        if st.get("character") != game.character:
            st = {"character": game.character, "last_pray": -1000,
                  "levels": {}, "mines_stairs": {}, "maxdepth": 1}
        self.st = st
        self.depth = -1
        self.adj_seen: set[Pos] = set()
        self.searched: dict[Pos, int] = {}
        self.bad: set[Pos] = set()
        self.peaceful: dict[Pos, int] = {}
        self.looked: dict[str, tuple[int, bool]] = {}
        self.looktext: dict[Pos, str] = {}
        self.shop: set[Pos] = set()
        self.upstairs: set[Pos] = set()
        self.nokick_level = -1
        self.engulf_t = -100
        self.trap_ok = False
        self.skip_check = False
        self.stood: set[Pos] = set()
        self.target_fail: dict[Pos, int] = {}
        self.search_target: Pos | None = None
        self.doors: set[Pos] = set()
        self.eye_hits = 0
        self.bad_t = 0
        self.tracef = open(HERE / "trace.txt", "a")
        self.actions = 0
        self.resting = False
        self.ov_t = -100
        self.longrest = False
        self.prev_hp = 0
        self.elb_t = -10
        self.stuck = 0
        self.last_level_turn = 0

    def trace(self, msg: str) -> None:
        st = self.g.obs.stats
        self.tracef.write("T%s D%s HP%s/%s XL%s %s\n" % (st.time, st.depth, st.hp, st.hp_max, st.xl, msg))

    # ---------------------------------------------------------- state
    def save(self) -> None:
        self.store_level()
        STATE.write_text(json.dumps(self.st))

    def store_level(self) -> None:
        if self.depth < 0:
            return
        self.st["levels"][str(self.depth)] = {
            "adj": [list(p) for p in self.adj_seen],
            "searched": [[p[0], p[1], n] for p, n in self.searched.items()],
            "bad": [list(p) for p in self.bad],
            "ups": [list(p) for p in self.upstairs],
            "since": self.last_level_turn,
        }

    def load_level(self, d: int) -> None:
        self.store_level()
        self.depth = d
        lv = self.st["levels"].get(str(d))
        self.peaceful = {}
        self.eye_hits = 0
        self.doors = set()
        self.shop = set()
        self.upstairs = {(a, b) for a, b in (lv or {}).get("ups", [])}
        self.bad_t = self.turn()
        self.search_target = None
        self.stood = set()
        self.target_fail = {}
        if lv:
            self.adj_seen = {(a, b) for a, b in lv["adj"]}
            self.searched = {(a, b): n for a, b, n in lv["searched"]}
            self.bad = set()
            self.last_level_turn = lv.get("since", self.turn())
        else:
            self.adj_seen, self.searched, self.bad = set(), {}, set()
            self.last_level_turn = self.turn()
        if d > self.st.get("maxdepth", 1):
            self.st["maxdepth"] = d

    # ---------------------------------------------------------- reading
    def turn(self) -> int:
        return self.g.obs.stats.time or 0

    def rows(self) -> list[str]:
        return self.g.obs.rows()

    def is_monster(self, x: int, y: int, ch: str) -> bool:
        if not (ch.isalpha() or ch in MONSTER_EXTRA):
            return False
        f = self.g.obs.fact(x, y)
        if f & (Fact.HERO | Fact.PET | Fact.STATUE):
            return False
        return True

    def passable(self, x: int, y: int, ch: str) -> bool:
        if ch in ".#<>_{" or ch in OBJ:
            if ch == "#":
                c = self.g.obs.cell(x, y).color
                if c in ("green", "cyan"):
                    return False
            return True
        if ch in "|-":
            return self.g.obs.cell(x, y).color == "brown"   # open door
        if ch == "+":
            return True   # door (closed) or spellbook
        if ch == "@" or ch.isalpha() or ch in MONSTER_EXTRA:
            return True
        if ch == "^":
            return self.trap_ok
        return False

    def is_door(self, x: int, y: int, ch: str) -> bool:
        if ch in "|-+" and self.g.obs.cell(x, y).color == "brown":
            self.doors.add((x, y))
            return True
        return (x, y) in self.doors

    # ---------------------------------------------------------- prompts
    def handle_need(self) -> bool:
        """Clear anything that is not the command prompt. False if closed."""
        for _ in range(50):
            need = self.g.need
            if need is None:
                return False
            if isinstance(need, KeyNeed) and need.kind == "command":
                return True
            if isinstance(need, AckNeed):
                t = self.g.text()
                if t.strip() and ("die" in t or "Goodbye" in t or "killed" in t):
                    log("TEXT: " + t.strip()[:300])
                self.g.ack()
            elif isinstance(need, YnNeed):
                p = need.prompt
                if p.startswith("Do you want"):
                    self.g.press("n")
                elif "Really attack" in p:
                    self.g.press("n")
                else:
                    log("YN cancel: " + p)
                    self.g.cancel()
            elif isinstance(need, MenuNeed):
                if need.mode == "none":
                    self.g.select([])
                else:
                    self.g.cancel()
            else:
                self.g.cancel()
        return self.g.need is not None

    # ---------------------------------------------------------- actions
    def inventory(self) -> list[str]:
        self.g.press("i")
        lines: list[str] = []
        need = self.g.need
        if isinstance(need, MenuNeed):
            lines = [("%s - %s" % (r.letter, r.text)) if r.letter else r.text
                     for r in self.g.menu_rows()]
        elif isinstance(need, AckNeed):
            lines = self.g.text().splitlines()
        self.handle_need()
        return lines

    def pray(self, why: str) -> None:
        log("PRAY (%s) T:%d hp %s/%s" % (why, self.turn(), self.g.obs.stats.hp,
                                          self.g.obs.stats.hp_max))
        c = self.g.log.cursor
        self.g.press("#")
        if isinstance(self.g.need, LineNeed):
            self.g.type("pray")
        if isinstance(self.g.need, YnNeed):
            self.g.press("y")
        self.handle_need()
        self.st["last_pray"] = self.turn()
        log("  " + " | ".join(m.text for m in self.g.log.since(c)))

    def engrave(self) -> None:
        log("ELBERETH T:%d hp %s/%s" % (self.turn(), self.g.obs.stats.hp, self.g.obs.stats.hp_max))
        self.g.press("E")
        for _ in range(10):
            need = self.g.need
            if isinstance(need, YnNeed):
                if "write with" in need.prompt:
                    self.g.press("-")
                elif "add to" in need.prompt:
                    self.g.press("n")
                else:
                    self.g.press("n")
            elif isinstance(need, AckNeed):
                self.g.ack()
            elif isinstance(need, LineNeed):
                self.g.type("Elbereth")
            else:
                break
        self.handle_need()

    def enhance(self) -> None:
        self.g.press("#")
        if isinstance(self.g.need, LineNeed):
            self.g.type("enhance")
        need = self.g.need
        if isinstance(need, MenuNeed):
            rows = [r for r in self.g.menu_rows() if r.selectable]
            log("ENHANCE options: %s" % [r.text for r in rows])
            if rows:
                self.g.select([rows[0]])
            else:
                self.g.select([])
        self.handle_need()

    def can_pray(self) -> bool:
        t = self.turn()
        lp = int(self.st["last_pray"])
        if lp < 0:
            return t > 150
        return t - lp > int(self.conf.get("pray_gap", 800))

    def food_letter(self, inv: list[str] | None = None) -> str | None:
        sec = ""
        for line in (inv if inv is not None else self.inventory()):
            low = line.lower()
            if " - " not in line:
                sec = line.strip()
                continue
            if sec == "Comestibles" and FOOD_RE.search(low) and "corpse" not in low:
                return line.strip()[0]
        return None

    def eat(self) -> bool:
        inv = self.inventory()
        letter = self.food_letter(inv)
        if letter is None:
            log("NO FOOD in inventory: " + " / ".join(inv))
            return False
        log("EAT %s T:%d" % (letter, self.turn()))
        self.g.press("e")
        need = self.g.need
        if isinstance(need, YnNeed) and "eat it" in need.prompt:
            self.g.press("n")
            need = self.g.need
        if isinstance(need, YnNeed):
            self.g.press(letter)
        self.handle_need()
        return True

    def maybe_pickup(self, seen: list[str]) -> None:
        hit = False
        for t in seen:
            low = t.lower()
            if "for sale" in low:
                return
            if "you see here" in low and "dagger" in low:
                hit = True
            if ("you see here" in low and FOOD_RE.search(low) and "corpse" not in low) \
                    or "there are several objects here" in low or "there are many objects here" in low:
                hit = True
        if not hit or not self.g.at_command:
            return
        self.g.press(",")
        need = self.g.need
        if isinstance(need, MenuNeed):
            want = [r for r in self.g.menu_rows() if r.selectable
                    and ((FOOD_RE.search(r.text.lower()) and "corpse" not in r.text.lower())
                         or "dagger" in r.text.lower())]
            if want:
                log("PICKUP %s" % [r.text for r in want])
                self.g.select(want)
            else:
                self.g.select([])
        elif isinstance(need, YnNeed):
            self.g.cancel()
        else:
            log("PICKUP single at T:%d" % self.turn())
        self.handle_need()

    def eat_corpse(self, d: Pos, name: str) -> None:
        h = self.g.obs.hero
        self.step(d)
        if self.g.obs.hero == h:
            return
        self.g.press("e")
        need = self.g.need
        if isinstance(need, YnNeed) and name + " corpse" in need.prompt:
            log("EAT CORPSE %s T:%d" % (name, self.turn()))
            self.g.press("y")
        elif self.g.need is not None and not self.g.at_command:
            self.g.cancel()
        self.handle_need()

    def fight(self, d: Pos) -> None:
        self.g.press("F")
        if self.g.at_command or (isinstance(self.g.need, KeyNeed) and self.g.need.kind == "direction"):
            self.g.press(DIRS[d])
        self.actions += 1
        self.handle_need()

    def step(self, d: Pos) -> None:
        h0 = self.g.obs.hero
        c0 = self.g.log.cursor
        self.g.press(DIRS[d])
        self.actions += 1
        said = " ".join(m.text for m in self.g.log.since(c0))
        if h0 is not None and "diagonally out of an intact doorway" in said:
            self.doors.add(h0)
        if h0 is not None and "diagonally into an intact doorway" in said:
            self.doors.add((h0[0] + d[0], h0[1] + d[1]))
        if (h0 is not None and d[0] and d[1] and self.g.last is not None
                and self.g.last.took_time is False and self.g.obs.hero == h0):
            tx, ty = h0[0] + d[0], h0[1] + d[1]
            if not self.is_monster(tx, ty, self.g.obs.rows()[ty][tx]):
                self.doors.add(h0)
                self.doors.add((tx, ty))
        if self.g.last is not None and self.g.last.took_time is False and h0:
            self.peaceful[(h0[0] + d[0], h0[1] + d[1])] = self.actions
        need = self.g.need
        if isinstance(need, YnNeed) and "Really attack" in need.prompt:
            self.g.press("n")
            h = self.g.obs.hero
            if h:
                self.peaceful[(h[0] + d[0], h[1] + d[1])] = self.actions
        elif isinstance(need, YnNeed) and "Really " in need.prompt and self.trap_ok \
                and "web" not in need.prompt:
            self.g.press("y")
        elif isinstance(need, YnNeed) and "Really " in need.prompt and h0 is not None:
            self.g.press("n")
            self.bad.add((h0[0] + d[0], h0[1] + d[1]))
        self.handle_need()

    # ---------------------------------------------------------- tactics
    def adjacent_hostile(self) -> Pos | None:
        h = self.g.obs.hero
        if h is None:
            return None
        rows = self.rows()
        best: Pos | None = None
        for d in DIRS:
            x, y = h[0] + d[0], h[1] + d[1]
            if not (0 <= x < 80 and 0 <= y < 21):
                continue
            ch = rows[y][x]
            if not self.is_monster(x, y, ch):
                continue
            if ch == "e":       # floating eye / gas spore: never melee
                continue
            p = self.peaceful.get((x, y))
            if p is not None and self.actions - p < 40:
                continue
            if self.is_peaceful(x, y, ch):
                continue
            if best is None or "holding you" in self.looktext.get((x, y), ""):
                best = d
        return best

    def is_peaceful(self, x: int, y: int, ch: str) -> bool:
        key = "%d,%d,%s" % (x, y, ch)
        t = self.turn()
        hit = self.looked.get(key)
        if hit is not None and t - hit[0] < 15:
            return hit[1]
        r = look(self.g, x, y)
        self.handle_need()
        txt = r.text
        self.looktext[(x, y)] = txt
        peace = "peaceful" in txt or "tame" in txt
        self.looked[key] = (t, peace)
        if peace:
            self.trace("LOOK %s" % txt.replace(chr(10), " ")[:80])
        return peace

    def bfs(self, start: Pos, goal_fn: Any, avoid_mon: bool = True
            ) -> list[Pos] | None:
        rows = self.rows()
        prev: dict[Pos, Pos | None] = {start: None}
        q: deque[Pos] = deque([start])
        while q:
            cur = q.popleft()
            if cur != start and goal_fn(cur):
                path = [cur]
                while prev[path[-1]] is not None:
                    p = prev[path[-1]]
                    assert p is not None
                    path.append(p)
                path.reverse()
                return path
            cx, cy = cur
            cdoor = self.is_door(cx, cy, rows[cy][cx])
            for d in DIRS:
                nx, ny = cx + d[0], cy + d[1]
                if not (0 <= nx < 80 and 1 <= ny < 21) or (nx, ny) in prev:
                    continue
                ch = rows[ny][nx]
                if not self.passable(nx, ny, ch) or (nx, ny) in self.bad:
                    continue
                if (nx, ny) in self.shop and cur not in self.shop:
                    continue
                if avoid_mon and self.is_monster(nx, ny, ch):
                    pt = self.peaceful.get((nx, ny))
                    if ch == "e" or (pt is not None and self.actions - pt < 40):
                        continue
                diag = d[0] != 0 and d[1] != 0
                if diag and (cdoor or self.is_door(nx, ny, ch)):
                    continue
                prev[(nx, ny)] = cur
                q.append((nx, ny))
        return None

    def shopish(self, p: Pos) -> bool:
        return p in self.shop

    def mark_shop(self) -> None:
        h = self.g.obs.hero
        if h is None or h in self.shop:
            return
        rows = self.rows()
        seen: set[Pos] = {h}
        q: deque[Pos] = deque([h])
        while q and len(seen) < 400:
            cx, cy = q.popleft()
            for d in DIRS:
                nx, ny = cx + d[0], cy + d[1]
                if not (0 <= nx < 80 and 1 <= ny < 21) or (nx, ny) in seen:
                    continue
                ch = rows[ny][nx]
                if ch in ".@" or ch in OBJ or ch.isalpha():
                    if self.is_door(nx, ny, ch):
                        continue
                    seen.add((nx, ny))
                    q.append((nx, ny))
        # keep the door/entry square itself usable
        self.shop |= seen
        log("SHOP marked %d cells T:%d" % (len(seen), self.turn()))

    def mark_seen(self) -> None:
        h = self.g.obs.hero
        if h is None:
            return
        self.stood.add(h)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                self.adj_seen.add((h[0] + dx, h[1] + dy))

    def is_frontier(self, p: Pos) -> bool:
        if p in self.shop:
            return False
        rows = self.rows()
        x, y = p
        if rows[y][x] == "%" and p not in self.stood and not self.shopish(p):
            return True
        if p in self.adj_seen:
            # we stood next to it; only frontier if a blank neighbour is unseen
            pass
        for d in DIRS:
            nx, ny = x + d[0], y + d[1]
            if not (0 <= nx < 80 and 1 <= ny < 21):
                continue
            if rows[ny][nx] == " " and (nx, ny) not in self.adj_seen:
                return True
        return False

    def walk_path(self, path: list[Pos], maxsteps: int = 60) -> str:
        """Walk along path step by step; stop on monsters or surprises."""
        rows = self.rows()
        for i in range(1, min(len(path), maxsteps + 1)):
            h = self.g.obs.hero
            if h is None:
                return "nohero"
            if self.adjacent_hostile() is not None:
                return "monster"
            nxt = path[i]
            if h != path[i - 1]:
                return "offpath"
            d = (nxt[0] - h[0], nxt[1] - h[1])
            ch = rows[nxt[1]][nxt[0]]
            if ch == "+" and self.is_door(nxt[0], nxt[1], ch):
                if not self.open_door(d, nxt):
                    return "door"
                rows = self.rows()
                continue
            cur_ch = self.rows()[nxt[1]][nxt[0]]
            if cur_ch == "e" and self.is_monster(nxt[0], nxt[1], cur_ch):
                return "eye-block"
            dep = self.g.obs.stats.depth
            c0 = self.g.log.cursor
            self.step(d)
            self.mark_seen()
            seen = [m.text for m in self.g.log.since(c0)]
            if any("Closed for inventory" in t for t in seen):
                self.nokick_level = self.depth
            if any("for sale" in t or "Welcome to" in t for t in seen):
                self.mark_shop()
                return "shop"
            self.maybe_pickup(seen)
            if self.g.need is None:
                return "closed"
            if self.g.obs.stats.depth != dep:
                return "level"
            if self.g.obs.hero != nxt:
                if self.g.obs.hero == h:
                    if self.is_monster(nxt[0], nxt[1], self.rows()[nxt[1]][nxt[0]]):
                        self.peaceful[nxt] = self.actions
                    self.bad_step(nxt)
                return "blocked"
            rows = self.rows()
        return "ok"

    def bad_step(self, p: Pos) -> None:
        self.stuck += 1
        if self.stuck >= 3:
            rows = self.rows()
            if not self.is_monster(p[0], p[1], rows[p[1]][p[0]]) and rows[p[1]][p[0]] not in "<>":
                self.bad.add(p)
            self.stuck = 0

    def open_door(self, d: Pos, p: Pos) -> bool:
        for _ in range(12):
            if self.g.obs.rows()[p[1]][p[0]] != "+":
                return True
            c = self.g.log.cursor
            self.g.press("o")
            if isinstance(self.g.need, KeyNeed) and self.g.need.kind == "direction":
                self.g.press(DIRS[d])
            self.handle_need()
            self.actions += 1
            said = " ".join(m.text for m in self.g.log.since(c))
            if "locked" in said and self.nokick_level == self.depth:
                self.bad.add(p)
                return False
            if "locked" in said:
                for _ in range(10):
                    if self.g.obs.rows()[p[1]][p[0]] != "+":
                        return True
                    if self.adjacent_hostile() is not None:
                        return False
                    self.g.press("^D")
                    if isinstance(self.g.need, KeyNeed) and self.g.need.kind == "direction":
                        self.g.press(DIRS[d])
                    self.handle_need()
                    self.actions += 1
                ch = self.g.obs.rows()[p[1]][p[0]]
                if ch == "+":
                    self.bad.add(p)
                    return False
                return True
            if "no door" in said or "This door is broken" in said:
                return True
        if self.g.obs.rows()[p[1]][p[0]] == "+":
            self.bad.add(p)
            return False
        return True

    def find_down(self) -> list[Pos]:
        out = []
        mines = self.st["mines_stairs"].get(str(self.depth))
        if self.st.get("use_mines") and mines:
            if tuple(mines) in self.g.obs.find(">") or self.g.obs.hero == tuple(mines):
                return [(mines[0], mines[1])]
        for p in self.g.obs.find(">"):
            if mines and list(p) == mines:
                continue
            out.append(p)
        return out

    def descend(self) -> bool:
        downs = self.find_down()
        h = self.g.obs.hero
        if not downs or h is None:
            return False
        tgt = downs[0]
        path = None
        if h not in downs:
            for cand in downs:
                path = self.bfs(h, lambda p, c=cand: p == c)
                if path is not None:
                    tgt = cand
                    break
        else:
            tgt = h
        if h != tgt:
            if path is None:
                if self.clear_eye(lambda p: p in downs):
                    return True
                self.trap_ok = True
                try:
                    tpath = self.bfs(h, lambda p: p in downs)
                    if tpath is not None:
                        log("WALK THROUGH TRAPS to %s T:%d" % (tpath[-1], self.turn()))
                        self.walk_path(tpath, 200)
                        return True
                finally:
                    self.trap_ok = False
                return False
            res = self.walk_path(path, 200)
            if self.g.obs.hero != tgt:
                return True
        if self.g.obs.hero == tgt:
            d0 = self.g.obs.stats.depth
            self.g.press(">")
            self.handle_need()
            d1 = self.g.obs.stats.depth
            log("DESCEND %s -> %s at T:%d (stairs %s)" % (d0, d1, self.turn(), tgt))
            if d1 is not None and d0 is not None and d1 > d0:
                self.st["last_stairs"] = [d0, tgt[0], tgt[1]]
        return True

    def clear_eye(self, goal: Any) -> bool:
        """A floating eye / gas spore blocks the only way: throw at it or hit it."""
        h = self.g.obs.hero
        if h is None:
            return False
        path = self.bfs(h, goal, avoid_mon=False)
        if path is None:
            return False
        rows = self.rows()
        for i, p in enumerate(path[1:], 1):
            if rows[p[1]][p[0]] == "e":
                if i > 1:
                    self.walk_path(path[:i], 60)
                    return True
                d = (p[0] - h[0], p[1] - h[1])
                self.eye_hits += 1
                dag = None
                for line in self.inventory():
                    if " - " in line and "dagger" in line and "weapon in" not in line:
                        dag = line.strip()[0]
                        break
                log("EYE at %s, throw=%s T:%d" % (p, dag, self.turn()))
                if dag is not None and self.eye_hits < 12:
                    self.g.press("t")
                    if isinstance(self.g.need, YnNeed):
                        self.g.press(dag)
                    if isinstance(self.g.need, KeyNeed) and self.g.need.kind == "direction":
                        self.g.press(DIRS[d])
                    self.handle_need()
                elif self.eye_hits > 15:
                    self.g.keys("F" + DIRS[d])
                    self.handle_need()
                else:
                    self.g.count("s", 5)
                    self.handle_need()
                return True
        return False

    def on_up_stairs(self) -> bool:
        return False

    def flee_walk(self, path: list[Pos]) -> None:
        """Walk toward the stairs, ignoring monsters, attacking only blockers."""
        for i in range(1, len(path)):
            h = self.g.obs.hero
            if h is None or h != path[i - 1]:
                return
            nxt = path[i]
            d = (nxt[0] - h[0], nxt[1] - h[1])
            rows = self.rows()
            if self.is_monster(nxt[0], nxt[1], rows[nxt[1]][nxt[0]]):
                self.fight(d)
                return
            self.step(d)
            if self.g.obs.hero == h or self.g.need is None:
                return
            st = self.g.obs.stats
            if st.hp is not None and st.hp_max is not None and (st.hp < 6 or st.hp * 7 < st.hp_max) and self.can_pray():
                return

    def descend_path_only(self) -> None:
        h = self.g.obs.hero
        downs = self.g.obs.find(">")
        if h is None or not downs:
            return
        path = self.bfs(h, lambda p: p in downs)
        if path is not None:
            self.walk_path(path, 40)

    def explore(self) -> str:
        h = self.g.obs.hero
        if h is None:
            return "nohero"
        path = self.bfs(h, self.is_frontier)
        if path is not None:
            self.search_target = None
            tgt = path[-1]
            r = self.walk_path(path, 40)
            if self.g.obs.hero != tgt and r in ("blocked", "door", "offpath"):
                n = self.target_fail.get(tgt, 0) + 1
                self.target_fail[tgt] = n
                if n >= 4:
                    self.trace("GIVE UP target %s" % (tgt,))
                    self.stood.add(tgt)
                    for d in DIRS:
                        self.adj_seen.add((tgt[0] + d[0], tgt[1] + d[1]))
            return "explore:" + r
        if self.clear_eye(self.is_frontier):
            return "eye"
        # nothing to explore: pick a search spot by score
        rows = self.rows()
        dist = self.distmap(h)

        def edge(x: int, y: int) -> int:
            return sum(1 for d in DIRS
                       if 1 <= y + d[1] < 21 and 0 <= x + d[0] < 80
                       and rows[y + d[1]][x + d[0]] in " |-")

        def blanks(x: int, y: int) -> int:
            n = 0
            for yy in range(max(1, y - 4), min(21, y + 5)):
                for xx in range(max(0, x - 8), min(80, x + 9)):
                    if rows[yy][xx] == " ":
                        n += 1
            return n

        best: Pos | None = None
        bscore = 1e9
        if self.search_target is not None and self.search_target in dist:
            best = self.search_target
            dist = {}
        for p, dd in dist.items():
            x, y = p
            e = edge(x, y)
            if e < 3 or p in self.shop:
                continue
            npass = sum(1 for d in DIRS if self.passable(x + d[0], y + d[1], rows[y + d[1]][x + d[0]])) if 1 <= y < 20 and 0 < x < 79 else 0
            dead = rows[y][x] == "#" and npass <= 1
            sc = self.searched.get(p, 0) * 6 + dd / 8.0 - blanks(x, y) / 25.0 - (4 if dead else 0)
            if sc < bscore:
                bscore, best = sc, p
        if best is None:
            self.g.count("s", 15)
            self.handle_need()
            return "search-none"
        if best == h:
            self.g.count("s", 15)
            self.handle_need()
            self.searched[h] = self.searched.get(h, 0) + 1
            self.search_target = None
            return "search"
        tgt = best
        self.search_target = tgt
        path = self.bfs(h, lambda q: q == tgt)
        if path is None:
            self.searched[tgt] = self.searched.get(tgt, 0) + 1
            self.search_target = None
            return "tosearch:nopath"
        r = self.walk_path(path, 80)
        if self.g.obs.hero != tgt and r in ("blocked", "door", "offpath"):
            self.searched[tgt] = self.searched.get(tgt, 0) + 1
            self.search_target = None
        return "tosearch:" + r

    def distmap(self, start: Pos) -> dict[Pos, int]:
        rows = self.rows()
        dist: dict[Pos, int] = {start: 0}
        q: deque[Pos] = deque([start])
        while q:
            cx, cy = q.popleft()
            cdoor = self.is_door(cx, cy, rows[cy][cx])
            for d in DIRS:
                nx, ny = cx + d[0], cy + d[1]
                if not (0 <= nx < 80 and 1 <= ny < 21) or (nx, ny) in dist:
                    continue
                ch = rows[ny][nx]
                if not self.passable(nx, ny, ch) or (nx, ny) in self.bad:
                    continue
                if d[0] and d[1] and (cdoor or self.is_door(nx, ny, ch)):
                    continue
                dist[(nx, ny)] = dist[(cx, cy)] + 1
                q.append((nx, ny))
        return dist

    # ---------------------------------------------------------- main loop
    def tick(self) -> str:
        if not self.handle_need():
            return "closed"
        st = self.g.obs.stats
        d = st.depth or 1
        if d != self.depth:
            came_down = self.depth > 0 and d > self.depth
            self.load_level(d)
            h0 = self.g.obs.hero
            if came_down and h0 is not None:
                self.upstairs.add(h0)
            if not self.skip_check:
                self.check_mines()
            self.skip_check = False
            if self.g.obs.stats.depth != d:
                return "branchfix"
        self.upstairs |= set(self.g.obs.find("<"))
        self.mark_seen()
        if self.turn() - self.bad_t > 300:
            self.bad.clear()
            self.target_fail.clear()
            self.bad_t = self.turn()
        hp, hpmax = st.hp or 1, st.hp_max or 1
        if self.turn() - self.engulf_t <= 3:
            if (hp < 6 or hp * 7 < hpmax) and self.can_pray():
                self.pray("engulfed")
                return "pray"
            self.fight((-1, 0))
            return "engulfed"
        # emergencies
        if (hp < 6 or hp * 7 < hpmax) and self.can_pray():
            self.pray("lowhp")
            return "pray"
        if self.st.get("lycan") and self.can_pray() and self.adjacent_hostile() is None:
            self.pray("lycanthropy")
            self.st["lycan"] = False
            return "pray"
        if st.hunger in ("Weak", "Fainting", "Fainted"):
            if self.can_pray():
                self.pray("weak")
                return "pray"
            if self.adjacent_hostile() is None and self.eat():
                return "eat"
        if st.hunger in ("Hungry", "Weak", "Fainting") and self.st.get("nofood_t", -999) + 50 < self.turn() \
                and (st.hunger != "Hungry" or self.adjacent_hostile() is None):
            if not self.eat():
                self.st["nofood_t"] = self.turn()
            else:
                return "eat"
        mon = self.adjacent_hostile()
        h = self.g.obs.hero
        dmg = max(0, self.prev_hp - hp)
        self.prev_hp = hp
        danger = hp < hpmax * float(self.conf.get("danger", 0.35)) or (mon is not None and hp - 2 * dmg < hpmax * 0.3)
        if hp < hpmax * float(self.conf.get("rest_lo", 0.6)):
            self.longrest = True
        if hp >= hpmax * float(self.conf.get("rest_hi", 0.9)) or st.hunger in ("Weak", "Fainting"):
            self.longrest = False
        # retreat state: resting on the upper level's '>'
        if self.st.get("retreat_to") is not None:
            if d < int(self.st["retreat_to"]):
                if mon is not None:
                    self.fight(mon)
                    return "rfight"
                if hp >= hpmax * 0.9 or self.turn() - int(self.st.get("retreat_t", 0)) > 400:
                    log("RETURN DOWN at hp %d/%d T:%d" % (hp, hpmax, self.turn()))
                    self.st["retreat_to"] = None
                    self.skip_check = True
                    self.g.press(">")
                    self.handle_need()
                    return "return"
                if h is not None and h not in self.g.obs.find(">") and self.find_down():
                    self.descend_path_only()
                    return "rwalk"
                self.g.count("s", 20)
                self.handle_need()
                if self.g.last is not None and self.g.last.took_time is False:
                    self.g.keys("ms")
                    self.handle_need()
                return "rrest"
            self.st["retreat_to"] = None
        if (danger or (self.longrest and mon is None)) and h is not None and d > 1 \
                and self.conf.get("stair_retreat", True) and self.turn() < int(self.conf.get("dash_turn", 4300)):
            ups = list(self.upstairs)
            if h in ups:
                log("RETREAT UP at hp %d/%d T:%d D%d" % (hp, hpmax, self.turn(), d))
                self.st["retreat_to"] = d
                self.st["retreat_t"] = self.turn()
                self.g.press("<")
                self.handle_need()
                if self.g.obs.stats.depth == d:
                    log("  not on up stairs; forgetting %s" % (h,))
                    self.upstairs.discard(h)
                    self.st["retreat_to"] = None
                return "retreat"
            if ups:
                path = self.bfs(h, lambda p: p in ups, avoid_mon=False)
                if path is not None and len(path) <= int(self.conf.get("retreat_dist", 15)) and mon is None:
                    self.flee_walk(path)
                    return "flee"
        if danger and h is not None and h in self.find_down():
            log("ESCAPE DOWN at hp %d/%d" % (hp, hpmax))
            self.descend()
            return "escape"
        if danger and h is not None:
            here_elb = self.st.get("elb") == [h[0], h[1], d]
            if not here_elb or (mon is not None and dmg > 0 and self.turn() - self.elb_t > 10):
                self.elb_t = self.turn()
                self.engrave()
                self.st["elb"] = [h[0], h[1], d]
                self.resting = True
                return "elbereth"
        if self.resting and self.st.get("elb") == ([h[0], h[1], d] if h else None):
            if hp >= hpmax * float(self.conf.get("rest_hi", 0.9)):
                self.resting = False
            else:
                if mon is not None:
                    rows = self.rows()
                    ch = rows[h[1] + mon[1]][h[0] + mon[0]] if h else "?"
                    if True:
                        self.fight(mon)
                        return "fight"
                self.g.keys("ms")
                self.handle_need()
                return "elbrest"
        if mon is not None:
            c = self.g.log.cursor
            self.fight(mon)
            said = " ".join(m.text for m in self.g.log.since(c))
            if "You kill the " in said and self.g.obs.stats.hunger is not None \
                    and self.g.obs.stats.hunger != "Satiated":
                name = said.split("You kill the ")[1].split("!")[0]
                if name in SAFE_CORPSES:
                    self.eat_corpse(mon, name)
            return "fight"
        if hp < hpmax * float(self.conf.get("rest_lo", 0.6)):
            self.longrest = True
        if hp >= hpmax * float(self.conf.get("rest_hi", 0.9)) or st.hunger in ("Weak", "Fainting"):
            self.longrest = False
        if self.longrest and h is not None and self.turn() < int(self.conf.get("dash_turn", 4300)):
            if self.st.get("elb") != [h[0], h[1], d]:
                self.engrave()
                self.st["elb"] = [h[0], h[1], d]
                return "elbereth"
            self.g.count("s", 20)
            self.handle_need()
            if self.g.last and self.g.last.took_time is False:
                self.g.keys("ms")   # force a rest turn
                self.handle_need()
            return "rest"
        if (not self.st.get("use_mines") and str(d - 1) in self.st["mines_stairs"]
                and self.turn() - self.last_level_turn > int(self.conf.get("stuck_turns", 800))
                and h is not None and not self.find_down()):
            ups = list(self.upstairs)
            log("STUCK on Dlvl %d since T%d: switching to the Mines above" % (d, self.last_level_turn))
            self.st["use_mines"] = True
            if h not in ups and ups:
                path = self.bfs(h, lambda p: p in ups, avoid_mon=False)
                if path is not None:
                    self.st["go_up"] = True
                    self.trap_ok = True
                    try:
                        self.walk_path(path, 300)
                    finally:
                        self.trap_ok = False
                    return "tomines"
                self.st["use_mines"] = False
                return "tomines-fail"
            self.g.press("<")
            self.handle_need()
            return "tomines"
        if self.may_descend() and self.descend():
            return "descend"
        return self.explore()

    def may_descend(self) -> bool:
        st = self.g.obs.stats
        t = self.turn()
        if (self.conf.get("mines") and not self.st.get("in_mines")
                and 2 <= (st.depth or 1) <= 4):
            key = "branch_%d" % (st.depth or 1)
            if key not in self.st and t - self.ov_t >= 30:
                self.ov_t = t
                txt = self.overview()
                if self.level_has_branch(txt, st.depth or 1):
                    self.st[key] = True
                    log("BRANCH seen on Dlvl %s" % st.depth)
            if not self.st.get(key):
                h = self.g.obs.hero
                if h is not None and self.bfs(h, self.is_frontier) is not None \
                        and t - self.last_level_turn < 1200:
                    return False
        if t >= self.conf.get("dash_turn", 4300):
            return True
        hp, hpmax = st.hp or 1, st.hp_max or 1
        if hp < hpmax * float(self.conf.get("descend_hp", 0.7)):
            return False
        xl = st.xl or 1
        d = st.depth or 1
        lt = int(self.conf.get("level_turns", 600))
        on_level = t - self.last_level_turn
        if (st.depth or 1) <= int(self.conf.get("explore_upto", 0)) and on_level < 700:
            h = self.g.obs.hero
            if h is not None and self.bfs(h, self.is_frontier) is not None:
                return False
        if self.conf.get("full_explore"):
            if d > xl + int(self.conf.get("xl_margin", 2)) and on_level < 2 * lt:
                return False
            h = self.g.obs.hero
            if on_level > lt or h is None:
                return True
            return self.bfs(h, self.is_frontier) is None
        if d < xl + self.conf.get("xl_margin", 2):
            return True
        return bool(on_level > lt)

    def overview(self) -> str:
        self.g.press("^O")
        txt = ""
        need = self.g.need
        if isinstance(need, AckNeed):
            txt = self.g.text()
        elif isinstance(need, MenuNeed):
            txt = "\n".join(r.text for r in self.g.menu_rows())
        self.handle_need()
        return txt

    def level_has_branch(self, txt: str, d: int) -> bool:
        cur = None
        for line in txt.splitlines():
            st = line.strip()
            if st.startswith("Level "):
                try:
                    cur = int(st.split()[1].rstrip(":"))
                except ValueError:
                    cur = None
            elif not line.startswith(" "):
                cur = None
            if cur == d and "Gnomish Mines" in line and "Stairs down" in line:
                return True
        return False

    def check_mines(self) -> None:
        """After going down from 2..4: are we in the branch we want?"""
        if self.depth < 3 or self.depth > 5:
            return
        ls = self.st.get("last_stairs")
        if not ls or ls[0] != self.depth - 1:
            return
        txt = self.overview()
        log("OVERVIEW: " + txt.replace("\n", " / ")[:400])
        inm = "Gnomish Mines" in txt and self.in_mines(txt)
        if self.conf.get("mines") or self.st.get("use_mines"):
            if inm:
                self.st["in_mines"] = True
                log("IN MINES (wanted)")
            elif self.level_has_branch(txt, ls[0]):
                log("MAIN, but mines wanted: going back up")
                self.st["mines_stairs"][str(ls[0])] = [ls[1], ls[2]]
                self.go_up()
            return
        if inm:
            log("IN MINES: going back up")
            self.st["mines_stairs"][str(ls[0])] = [ls[1], ls[2]]
            self.go_up()

    def in_mines(self, txt: str) -> bool:
        sec = ""
        for line in txt.splitlines():
            if not line.startswith(" ") and line.strip():
                sec = line
            if "<-" in line or "you are here" in line.lower():
                return "Mines" in sec
        return False

    def go_up(self) -> None:
        h = self.g.obs.hero
        ups = self.g.obs.find("<")
        if h is not None and h in ups or not ups:
            pass
        if ups and h is not None and h != ups[0]:
            path = self.bfs(h, lambda p: p == ups[0])
            if path:
                self.walk_path(path, 200)
        d0 = self.g.obs.stats.depth
        self.g.press("<")
        self.handle_need()
        log("  go_up: depth %s -> %s" % (d0, self.g.obs.stats.depth))
        self.st["go_up"] = False


def create(game: Game) -> None:
    for _ in range(40):
        need = game.need
        if need is None:
            print("closed")
            return
        if game.at_command:
            break
        if isinstance(need, YnNeed):
            print("YN:", need.prompt)
            game.press("n")
        elif isinstance(need, MenuNeed):
            rows = [r.text for r in game.menu_rows() if r.selectable]
            print("MENU:", rows)
            low = " ".join(rows).lower()
            if "valkyrie" in low:
                game.select("Valkyrie")
            elif "human" in low:
                game.select("human")
            elif "female" in low:
                game.select("female")
            elif "lawful" in low:
                game.select("lawful")
            elif "no, just start play" in low:
                game.select("No, just start play")
            elif any(t.lower().startswith("yes") for t in rows):
                yes = [r for r in game.menu_rows() if r.selectable and r.text.lower().startswith("yes")]
                game.select([yes[0]])
            else:
                game.select([])
        elif isinstance(need, AckNeed):
            game.ack()
        else:
            print("other need", need)
            return
    settle(game)


def main(game: Game) -> None:
    if not game.at_command and isinstance(game.need, YnNeed) and "Shall I pick" in game.need.prompt:
        create(game)
    conf: dict[str, Any] = {"max_actions": 3000, "turn_cap": 4995}
    if CONF.exists():
        conf.update(json.loads(CONF.read_text()))
    bot = Bot(game, conf)
    if conf.get("debug_inv"):
        log("INV: " + " / ".join(bot.inventory()))
        log("FOOD LETTER: %s" % bot.food_letter())
    t0 = time.time()
    counts: dict[str, int] = {}
    last_t = -1
    same = 0
    try:
        while bot.actions < conf["max_actions"]:
            if game.need is None:
                break
            if bot.turn() >= conf["turn_cap"]:
                log("TURN CAP reached")
                break
            if bot.st.get("go_up"):
                bot.go_up()
                continue
            c = game.log.cursor
            r = bot.tick()
            bot.actions += 1
            said = " | ".join(m.text for m in game.log.since(c))
            if "feel feverish" in said:
                bot.st["lycan"] = True
            if any(k in said for k in ("engulfs you", "swallows you", "laden with moisture",
                                        "The exit?", "You are engulfed", "totally digested",
                                        "You are pummeled", "You are covered with")):
                bot.engulf_t = bot.turn()
            if "expelled" in said or "You get regurgitated" in said:
                bot.engulf_t = -100
            if "more confident in your" in said and game.at_command:
                bot.enhance()
            bot.trace(r + " | " + said[:300])
            k = r.split(":")[0]
            counts[k] = counts.get(k, 0) + 1
            if r == "closed":
                break
            t = bot.turn()
            if t == last_t:
                same += 1
                if same > 30:
                    log("NO TIME PASSING; r=%s; random step" % r)
                    import random
                    bot.step(random.choice(list(DIRS)))
                    game.keys("ms")
                    bot.handle_need()
                    same = 0
            else:
                same = 0
            last_t = t
    except GameOver as e:
        log("GAME OVER " + str(e))
    finally:
        if game.need is not None:
            bot.save()
    log("counts %s, %.1fs, actions %d" % (counts, time.time() - t0, bot.actions))
    if game.need is None:
        log("ENDING: " + " / ".join(game.ending))
    else:
        print(game.screen())
