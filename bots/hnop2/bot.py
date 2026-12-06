"""hnop2 autonomous explorer: fight, eat, pray, explore, descend.

Run: nhsdk run hnop2 bots/hnop2/bot.py
Config (optional) in cfg.json next to this file.
"""

from __future__ import annotations

import json
import time
from collections import deque
from pathlib import Path
from typing import Any

from nhsdk import (AckNeed, Fact, Game, GameOver, KeyNeed, LineNeed, MenuNeed,
                   YnNeed, here, look)

HERE = Path(__file__).parent
STATE = HERE / "state.json"
CFG = HERE / "cfg.json"

DIRS: dict[tuple[int, int], str] = {
    (-1, 0): "h", (1, 0): "l", (0, -1): "k", (0, 1): "j",
    (-1, -1): "y", (1, -1): "u", (-1, 1): "b", (1, 1): "n",
}
MON = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ@&';:~")
OBJ = set(")[%?/=!(\"*$")
FLOOR = set(".<>{_\\")
SAFE_CORPSES = {
    "jackal", "coyote", "fox", "newt", "sewer rat", "giant rat", "gnome",
    "gnome lord", "gnome king", "dwarf", "hobbit", "gecko", "lichen", "iguana",
    "jaguar", "wolf", "rothe", "hill orc", "Mordor orc", "Uruk-hai", "orc",
    "pony", "horse", "warhorse", "dingo", "large dog", "dog", "little dog",
    "giant beetle", "hill giant", "lynx", "panther", "werejackal",
    "floating eye", "giant ant", "dwarf lord", "dwarf king", "goblin",
    "hobgoblin", "bugbear", "mountain gnome", "black bear", "brown bear",
    "wererat", "kitten", "housecat", "large cat", "rock piercer",
    "baby crocodile", "crocodile", "leocrotta", "gnome mummy",
}
SAFE_CORPSES -= {"werejackal", "wererat", "gnome mummy", "kitten", "housecat",
                 "large cat", "dog", "little dog", "large dog"}


FOODS = ("food ration", "cram ration", "lembas wafer", "fortune cookie", "apple",
         "carrot", "orange", "pear", "banana", "melon", "C-ration", "K-ration",
         "slime mold", "candy bar", "pancake", "cream pie", "meatball",
         "tripe ration", "egg", "kelp frond", "eucalyptus leaf", "huge chunk of meat",
         "meat stick", "lump of royal jelly", "clove of garlic", "sprig of wolfsbane")


def is_food(text: str) -> bool:
    return any(f in text for f in FOODS) and "corpse" not in text and "tin" not in text.split()


class Stop(Exception):
    pass


class Bot:
    def __init__(self, game: Game) -> None:
        self.g = game
        cfg: dict[str, Any] = json.loads(CFG.read_text()) if CFG.exists() else {}
        self.wall = float(cfg.get("wall", 420))
        self.debug = bool(cfg.get("debug", False))
        self.max_turns = int(cfg.get("turns", 1500))
        self.max_ticks = int(cfg.get("ticks", 100000))
        self.turn_cap = int(cfg.get("cap", 5000))
        self.descend_hp = float(cfg.get("descend_hp", 0.85))
        self.t0 = time.time()
        st: dict[str, Any] = json.loads(STATE.read_text()) if STATE.exists() else {}
        if st.get("character") != game.character:
            st = {"character": game.character, "last_pray": -1000, "levels": {},
                  "events": []}
        self.st = st
        self.events: list[str] = []
        self.peaceful: set[tuple[int, int]] = set()
        self.blocked_edges: set[tuple[tuple[int, int], tuple[int, int]]] = set()
        self.bad_targets: dict[tuple[int, int], int] = {}
        self.no_food = False
        self.elbereth_at: tuple[int, int] | None = None
        self.last_kill: tuple[tuple[int, int], str, int] | None = None
        self.start_time = self.time()
        self.cur_depth = -1
        self.idle_steps = 0
        self.look_cache: dict[tuple[int, int, int], bool] = {}
        self.came_down = False
        self.asleep_cache: dict[tuple[int, int, int], bool] = {}
        self.trace: list[str] = []
        self.positions: list[tuple[int, int] | None] = []
        self.stuck_reported = -1000
        self.last_goal: tuple[int, int] | None = None
        self.decision = ""
        self.gear_checked = -1000
        self.last_hp = 0
        self.no_elb_until = -1
        self.no_throw_until = -1
        self.hit_resting = 0
        self.search_goal: tuple[int, int] | None = None
        self.search_goal_t = 0
        self.no_explore_until = -1
        self.trail: list[tuple[int, int]] = []
        self.want_dagger = True
        self.avoid_down_until = -1

    # ------------------------------------------------------------ basics
    def time(self) -> int:
        return self.g.obs.stats.time or 0

    def log(self, s: str) -> None:
        line = "T%d D%s HP%s/%s: %s" % (self.time(), self.g.obs.stats.depth,
                                       self.g.obs.stats.hp, self.g.obs.stats.hp_max, s)
        self.events.append(line)
        print(line)

    def lvl(self) -> dict[str, Any]:
        d = str(self.g.obs.stats.depth)
        levels: dict[str, Any] = self.st["levels"]
        if d not in levels:
            levels[d] = {"visited": [], "searched": {}, "down": None, "arrived": self.time()}
        lv: dict[str, Any] = levels[d]
        return lv

    def save(self) -> None:
        self.st["events"] = (self.st.get("events", []) + self.events)[-300:]
        self.events = []
        STATE.write_text(json.dumps(self.st))

    def resolve(self) -> None:
        """Bring the game back to the command prompt, answering safely."""
        g = self.g
        for _ in range(40):
            need = g.need
            if need is None:
                raise GameOver("closed")
            if g.at_command:
                return
            if isinstance(need, AckNeed):
                g.ack()
            elif isinstance(need, MenuNeed):
                if need.mode == "none":
                    g.select([])
                else:
                    self.log("menu cancelled: %s" % need.content[:60])
                    g.cancel()
            elif isinstance(need, YnNeed):
                p = need.prompt
                if "Really attack" in p:
                    g.press("n")
                elif ("hole" in p or "trap door" in p) and p.startswith("Really step") \
                        and self.want_down():
                    self.log("jumping into: %s" % p)
                    self.came_down = True
                    g.press("y")
                elif p.startswith("Do you want") and ("possessions" in p or "see" in p or "account" in p or "attributes" in p or "conduct" in p or "overview" in p):
                    g.press("n")
                elif p.startswith("Really step") and any(t in p for t in (
                        "web", "pit", "falling rock", "squeaky", "rust", "bear trap",
                        "arrow", "dart", "magic trap", "teleport")) \
                        and "level teleport" not in p:
                    self.log("accepting: %s" % p)
                    g.press("y")
                elif need.choices and "n" in need.choices:
                    self.log("yn->n: %s" % p)
                    g.press("n")
                else:
                    self.log("yn cancel: %s" % p)
                    g.cancel()
            else:
                self.log("cancel need %s %s" % (type(need).__name__, getattr(need, "prompt", "")))
                g.cancel()
        raise Stop("could not resolve prompts")

    def msgs_since(self, c: int) -> list[str]:
        return [m.text for m in self.g.log.since(c)]

    # ------------------------------------------------------------ map
    def is_monster(self, x: int, y: int) -> bool:
        o = self.g.obs
        c = o.cell(x, y)
        f = o.fact(x, y)
        if f & (Fact.HERO | Fact.PET | Fact.STATUE):
            return False
        return c.char in MON and c.char != "I"

    def passable(self, x: int, y: int) -> bool:
        o = self.g.obs
        c = o.cell(x, y)
        ch = c.char
        f = o.fact(x, y)
        if f & Fact.STATUE:
            return False
        if self.avoid_melee(x, y):
            return False
        if ch in FLOOR or ch in OBJ:
            return True
        if ch == "#":
            return c.color not in ("green", "cyan")
        if ch in "|-":
            return c.color in ("brown", "yellow")
        if ch == "+":
            return c.color in ("brown", "yellow")
        if ch in MON or ch == "I":
            return True
        if ch in "0`":
            return True
        return False

    def avoid_melee(self, x: int, y: int) -> bool:
        o = self.g.obs
        c = o.cell(x, y)
        if o.fact(x, y) & (Fact.HERO | Fact.PET):
            return False
        if c.char == "e":
            return not (c.color == "gray" and (o.stats.hp or 0) >= 28)
        if c.char == "F":
            return c.color in ("yellow", "green", "red")
        return False

    def is_door(self, x: int, y: int) -> bool:
        c = self.g.obs.cell(x, y)
        return c.char in "|-+" and c.color in ("brown", "yellow")

    def step_cost(self, x: int, y: int) -> int:
        ch = self.g.obs.cell(x, y).char
        if ch in "0`":
            return 8
        if ch == "^":
            return 50
        if self.is_monster(x, y):
            return 6
        return 1

    def neighbors(self, x: int, y: int) -> list[tuple[int, int]]:
        out = []
        for (dx, dy) in DIRS:
            nx, ny = x + dx, y + dy
            if 0 <= nx < 80 and 1 <= ny < 21:
                out.append((nx, ny))
        return out

    def can_step(self, a: tuple[int, int], b: tuple[int, int]) -> bool:
        if (a, b) in self.blocked_edges:
            return False
        if not self.passable(*b) and self.g.obs.cell(*b).char != "^":
            return False
        diag = a[0] != b[0] and a[1] != b[1]
        if diag and (self.is_door(*a) or self.is_door(*b)):
            return False
        return True

    def dijkstra(self, start: tuple[int, int]) -> tuple[dict[tuple[int, int], int], dict[tuple[int, int], tuple[int, int]]]:
        import heapq
        dist = {start: 0}
        prev: dict[tuple[int, int], tuple[int, int]] = {}
        pq = [(0, start)]
        while pq:
            d, p = heapq.heappop(pq)
            if d > dist.get(p, 1 << 30):
                continue
            for q in self.neighbors(*p):
                if not self.can_step(p, q):
                    continue
                nd = d + self.step_cost(*q)
                if nd < dist.get(q, 1 << 30):
                    dist[q] = nd
                    prev[q] = p
                    heapq.heappush(pq, (nd, q))
        return dist, prev

    def first_step(self, prev: dict[tuple[int, int], tuple[int, int]],
                   start: tuple[int, int], goal: tuple[int, int]) -> tuple[int, int]:
        p = goal
        while prev.get(p) != start:
            p = prev[p]
        return p

    # ------------------------------------------------------------ actions
    def can_pray(self) -> bool:
        t = self.time()
        last = int(self.st.get("last_pray", -1000))
        if last < 0:
            return t >= 200
        return t - last >= 500

    def pray(self) -> None:
        g = self.g
        c = g.log.cursor
        g.press("#")
        g.type("pray")
        if isinstance(g.need, YnNeed):
            g.press("y")
        self.resolve()
        self.st["last_pray"] = self.time()
        self.log("PRAYED: " + " | ".join(self.msgs_since(c)))

    def eat(self, corpse_ok: bool) -> bool:
        """Eat a safe corpse here (if corpse_ok) or else inventory food."""
        g = self.g
        c = g.log.cursor
        g.press("e")
        ate = False
        for _ in range(10):
            need = g.need
            if isinstance(need, YnNeed) and "here; eat" in need.prompt \
                    and "corpse" not in need.prompt:
                if is_food(need.prompt) and not ate:
                    g.press("y")
                    ate = True
                else:
                    g.press("n")
            elif isinstance(need, YnNeed) and "corpse here; eat" in need.prompt:
                p = need.prompt
                name = p.split("There is a ")[-1].split("There are ")[-1]
                name = name.split(" corpse")[0]
                for art in ("an ", "a "):
                    if name.startswith(art):
                        name = name[len(art):]
                if corpse_ok and name in SAFE_CORPSES:
                    g.press("y")
                    ate = True
                else:
                    g.press("n")
            elif isinstance(need, YnNeed) and "want to eat" in need.prompt:
                letters = need.letters or ""
                letters = "".join(ch for ch in letters if ch.isalpha())
                if letters and not ate and not corpse_ok:
                    g.press(letters[0])
                    ate = True
                else:
                    g.cancel()
                    if not letters and not corpse_ok:
                        self.no_food = True
            elif isinstance(need, YnNeed) and "Stop eating" in need.prompt:
                g.press("y")
            else:
                break
        self.resolve()
        said = self.msgs_since(c)
        if any("don't have anything to eat" in s for s in said):
            self.no_food = True
        self.log("eat: " + " | ".join(said)[:200])
        return ate

    def engrave_elbereth(self) -> None:
        g = self.g
        c = g.log.cursor
        g.press("E")
        for _ in range(10):
            need = g.need
            if isinstance(need, YnNeed) and "write with" in need.prompt:
                g.press("-")
            elif isinstance(need, YnNeed) and "add to the current" in need.prompt:
                g.press("n")
            elif isinstance(need, YnNeed):
                g.press("n")
            elif isinstance(need, AckNeed):
                g.ack()
            elif isinstance(need, LineNeed):
                g.type("Elbereth")
            else:
                break
        self.resolve()
        self.elbereth_at = g.obs.hero
        self.last_hp = g.obs.stats.hp or 0
        self.log("ELBERETH: " + " | ".join(self.msgs_since(c))[:200])

    def overview(self) -> str:
        g = self.g
        c = g.log.cursor
        lines: list[str] = []
        g.press("#")
        g.type("overview")
        for _ in range(10):
            need = g.need
            if isinstance(need, AckNeed):
                lines.append(g.text())
                g.ack()
            elif isinstance(need, MenuNeed):
                lines.append(need.content)
                lines.extend(r.text for r in g.menu_rows())
                g.cancel()
            else:
                break
        self.resolve()
        return "\n".join(self.msgs_since(c) + lines)

    def in_mines(self) -> bool:
        txt = self.overview()
        cur = ""
        for line in txt.splitlines():
            low = line.lower()
            if line.startswith(" "):
                pass
            elif "gnomish mines" in low:
                cur = "mines"
            elif low.strip().startswith("the dungeons of doom") or "dungeons of doom" in low:
                cur = "dod"
            elif "sokoban" in low:
                cur = "soko"
            if "you are here" in low:
                return cur == "mines"
        if self.debug:
            self.log("overview: " + txt.replace("\n", " / ")[:300])
        return False

    def visible_hostiles(self, h: tuple[int, int], rng: int = 7) -> list[tuple[int, int]]:
        o = self.g.obs
        out = []
        for y in range(1, 21):
            for x in range(80):
                if max(abs(x - h[0]), abs(y - h[1])) > rng:
                    continue
                if not self.is_monster(x, y) or (x, y) in self.peaceful:
                    continue
                if o.fact(x, y) & Fact.DETECTED:
                    continue
                out.append((x, y))
        return out

    def is_peaceful_look(self, q: tuple[int, int]) -> bool:
        key = (q[0], q[1], self.time())
        if key in self.look_cache:
            return self.look_cache[key]
        r = look(self.g, q[0], q[1])
        self.resolve()
        pc = "peaceful" in r.text
        self.asleep_cache[key] = "asleep" in r.text
        self.look_cache[key] = pc
        if pc:
            self.peaceful.add(q)
        return pc

    def adjacent_hostiles(self) -> list[tuple[int, int]]:
        h = self.g.obs.hero
        if h is None:
            return []
        out = []
        for q in self.neighbors(*h):
            if self.is_monster(*q) and q not in self.peaceful:
                out.append(q)
        return out

    def attack(self, q: tuple[int, int]) -> None:
        g = self.g
        h = g.obs.hero
        assert h is not None
        ch = g.obs.cell(*q).char
        if self.avoid_melee(*q):
            self.log("refusing to melee %s" % ch)
            g.keys("ms")
            self.resolve()
            return
        d = DIRS[(q[0] - h[0], q[1] - h[1])]
        c = g.log.cursor
        g.press(d)
        if isinstance(g.need, YnNeed) and "Really attack" in g.need.prompt:
            g.press("n")
            self.peaceful.add(q)
            self.resolve()
            return
        self.resolve()
        said = self.msgs_since(c)
        if self.debug:
            self.log("attack %s %s at %s: %s" % (d, ch, q, said))
        for s in said:
            if s.startswith("You kill") or s.startswith("You destroy"):
                name = s.split(" the ", 1)[-1].rstrip("!.")
                self.last_kill = (q, name, self.time())
                self.log("kill %s (%s)" % (name, ch))
                st_kills = self.st.setdefault("kills", 0)
                self.st["kills"] = st_kills + 1

    def step_to(self, q: tuple[int, int]) -> bool:
        g = self.g
        h = g.obs.hero
        assert h is not None
        d = DIRS[(q[0] - h[0], q[1] - h[1])]
        c = g.log.cursor
        door_locked = False
        g.press(d)
        if isinstance(g.need, YnNeed) and "Really attack" in g.need.prompt:
            g.press("n")
            self.peaceful.add(q)
        self.resolve()
        said = self.msgs_since(c)
        if any("locked" in s for s in said):
            door_locked = True
        if g.obs.hero != h and not self.shop_here(said):
            for m in said:
                if m.startswith("You see here") and (is_food(m) or "dagger" in m):
                    self.pickup_food()
                    break
        if door_locked:
            self.kick(d, q)
            return False
        if g.obs.hero == h:
            if g.last is None or g.last.took_time is not True:
                self.blocked_edges.add((h, q))
            return False
        return True

    def shop_here(self, said: list[str]) -> bool:
        return any("for sale" in m or "zorkmid" in m for m in said)

    def kick(self, d: str, q: tuple[int, int]) -> None:
        g = self.g
        for _ in range(12):
            if self.adjacent_hostiles():
                return
            c = g.log.cursor
            g.press("^D")
            if isinstance(g.need, KeyNeed) and g.need.kind == "direction":
                g.press(d)
            self.resolve()
            said = " | ".join(self.msgs_since(c))
            if "WHAMM" not in said:
                self.log("kick: " + said[:120])
                if "Ouch" in said or "can't" in said or "nothing" in said:
                    self.blocked_edges.add((g.obs.hero or q, q))
                return

    # ------------------------------------------------------------ main policy
    def tick(self) -> None:
        g = self.g
        self.resolve()
        self.peaceful.clear()
        o = g.obs
        s = o.stats
        h = o.hero
        if h is None:
            g.press("s")
            self.resolve()
            return
        hp, mhp = s.hp or 1, s.hp_max or 1
        xl = s.xl or 1
        depth = s.depth or 1
        if s.depth != self.cur_depth:
            prev_depth = self.cur_depth
            self.cur_depth = depth
            self.peaceful.clear()
            self.blocked_edges.clear()
            self.bad_targets.clear()
            self.log("on level %s (xl %d)" % (s.depth, xl))
            if self.came_down and prev_depth == depth - 1 and 2 <= depth <= 5 \
                    and self.in_mines():
                self.log("this is the Gnomish Mines: going back up")
                plv: dict[str, Any] = self.st["levels"][str(prev_depth)]
                plv.setdefault("mines_down", []).append(plv.get("down"))
                plv["down"] = None
                self.st["levels"].pop(str(depth), None)
                g.press("<")
                self.resolve()
                return
            self.came_down = False
        lv = self.lvl()
        if not self.trail or self.trail[-1] != h:
            self.trail.append(h)
            self.trail = self.trail[-30:]
        vis = lv["visited"]
        if [h[0], h[1]] not in vis:
            vis.append([h[0], h[1]])
        mines_down = [tuple(x) for x in lv.get("mines_down", []) if x]
        for d in o.find(">"):
            if d not in mines_down:
                lv["down"] = list(d)
        ups = o.find("<")
        if ups:
            lv["up"] = list(ups[0])
        if self.elbereth_at is not None and self.elbereth_at != h:
            self.elbereth_at = None
        frac = hp / mhp
        if self.time() - self.gear_checked > 150 and not self.adjacent_hostiles():
            self.gear_checked = self.time()
            self.ensure_gear()
            return
        if any("feverish" in m.text for m in g.log.last(3)):
            self.st["fever"] = True
        if self.st.get("fever") and self.can_pray():
            self.st["fever"] = False
            self.pray()
            return

        self.decision = '1.'
        # 1. emergencies
        if hp <= max(5, mhp // 7) and self.can_pray():
            self.pray()
            return
        if s.hunger in ("Weak", "Fainting"):
            if not self.no_food:
                self.eat(corpse_ok=False)
                if not self.no_food:
                    return
            last = int(self.st.get("last_pray", -1000))
            if self.can_pray() and (last < 0 or self.time() - last >= 900 or s.hunger == "Fainting"):
                self.pray()
                return
        hostiles = [q for q in self.adjacent_hostiles() if not self.is_peaceful_look(q)]
        visible = [q for q in self.visible_hostiles(h) if o.cell(*q).char not in "eF"]
        if not [q for q in hostiles if not self.avoid_melee(*q)] and self.throw_at_e(h):
            return
        up = lv.get("up")
        upq = (up[0], up[1]) if up else None
        if hostiles and ((len(hostiles) >= 2 and frac < 0.5) or (len(hostiles) >= 3 and frac < 0.75)) \
                and self.elbereth_at != h \
                and self.time() >= self.no_elb_until \
                and not any(o.cell(*q).char in "@AH" for q in hostiles):
            self.engrave_elbereth()
            return
        if frac < 0.35 and not self.can_pray() and (hostiles or visible):
            self.decision = 'flee'
            # flee upstairs if we stand on them
            if upq == h and depth > 1:
                self.log("fleeing upstairs")
                g.press("<")
                self.resolve()
                return
            if upq is not None and not hostiles and self.go_toward(h, upq, limit=25):
                return
            if hostiles and self.elbereth_at != h and self.time() >= self.no_elb_until \
                    and not any(o.cell(*q).char in "@A" for q in hostiles):
                self.engrave_elbereth()
                return
        if hostiles:
            if self.elbereth_at == h and frac < 0.6:
                txt = here(g).text
                self.resolve()
                if "Elbereth" in txt and hp >= self.last_hp:
                    self.last_hp = hp
                    g.keys("ms")
                    self.resolve()
                    return
                self.log("Elbereth gone or still hit; fighting")
                self.elbereth_at = None
                self.no_elb_until = self.time() + 8
                self.last_hp = hp
            targets = [q for q in hostiles if not self.avoid_melee(*q)]
            if targets:
                self.attack(targets[0])
                return
        self.decision = 'chase'
        # chase nearby visible hostiles (archers etc.) when healthy enough
        if visible and frac >= 0.45:
            visible.sort(key=lambda q: max(abs(q[0] - h[0]), abs(q[1] - h[1])))
            for q in visible[:3]:
                if self.is_peaceful_look(q):
                    continue
                if self.asleep_cache.get((q[0], q[1], self.time()), False):
                    continue
                if self.go_toward(h, q, limit=12):
                    return
        self.decision = 'eat'
        # eat fresh kill
        if self.last_kill is not None and s.hunger != "Satiated" and not visible:
            q, name, t = self.last_kill
            if name in SAFE_CORPSES and self.time() - t < 30:
                if h == q:
                    self.last_kill = None
                    self.eat(corpse_ok=True)
                    return
                if max(abs(q[0] - h[0]), abs(q[1] - h[1])) == 1 and self.can_step(h, q) \
                        and not self.is_monster(*q):
                    if self.step_to(q):
                        return
                self.last_kill = None
            else:
                self.last_kill = None
        if s.hunger == "Hungry" and not self.no_food and not visible:
            self.eat(corpse_ok=False)
            return
        self.decision = 'rest'
        # rest when hurt
        if frac < 0.7 or (frac < self.descend_hp and self.down_here(h)):
            if self.hit_resting > 0:
                # something unseen is hurting us here: back off along our trail
                for p in reversed(self.trail[:-1]):
                    if p != h and max(abs(p[0] - h[0]), abs(p[1] - h[1])) == 1 \
                            and self.can_step(h, p) and not self.is_monster(*p):
                        self.decision = "retreat"
                        self.hit_resting -= 1
                        self.step_to(p)
                        return
                self.hit_resting = 0
            g.count("s", self.n20())
            self.resolve()
            if g.last is not None and g.last.took_time is False:
                g.keys("ms")
                self.resolve()
            if (g.obs.stats.hp or 0) < hp:
                self.hit_resting = 4
            return
        self.decision = 'descend'
        # descend
        down = lv.get("down")
        on_level = self.time() - int(lv.get("arrived", 0))
        allowed = depth + 1 <= max(xl + 1, 4) or on_level > 1500 or self.st.get("dive", False)
        if self.time() < self.avoid_down_until:
            allowed = False
        if down is not None and allowed:
            dq = (down[0], down[1])
            if h == dq:
                c = g.log.cursor
                self.came_down = True
                g.press(">")
                self.resolve()
                if g.obs.stats.depth == s.depth:
                    self.came_down = False
                    self.log("could not descend: %s" % self.msgs_since(c))
                    lv["down"] = None
                else:
                    self.log("descended to %s" % g.obs.stats.depth)
                return
            if self.go_toward(h, dq):
                return
        self.decision = 'explore'
        # explore
        if self.explore(h, lv):
            return
        if down is not None and not allowed:
            self.decision = 'level'
            # level done, not yet allowed: rest/search near stairs to pass time
            dq = (down[0], down[1])
            if h != dq and self.time() >= self.avoid_down_until and self.go_toward(h, dq):
                return
            g.count("s", self.n20())
            self.resolve()
            return
        self.search_somewhere(h, lv)

    def inventory(self) -> list[tuple[str, str, str]]:
        """(section, letter, text) for each inventory item."""
        g = self.g
        g.press("i")
        out: list[tuple[str, str, str]] = []
        need = g.need
        if isinstance(need, MenuNeed):
            sec = ""
            for r in g.menu_rows():
                if not r.selectable:
                    sec = r.text
                elif r.key is not None:
                    out.append((sec, chr(r.key), r.text))
        self.resolve()
        if not g.at_command:
            g.cancel()
        self.resolve()
        return out

    def ensure_gear(self) -> None:
        g = self.g
        inv = self.inventory()
        wielded = any("weapon in" in t or ("wielded" in t and "not wielded" not in t)
                      for _, _, t in inv)
        if not wielded:
            for want in ("long sword", "dwarvish mattock", "battle-axe", "axe", "dagger", "spear"):
                for sec, k, t in inv:
                    if sec.startswith("Weapons") and want in t and "cursed" not in t.replace("uncursed", ""):
                        c = g.log.cursor
                        g.press("w")
                        if isinstance(g.need, YnNeed):
                            g.press(k)
                        self.resolve()
                        self.log("wield %s: %s" % (t, self.msgs_since(c)))
                        break
                else:
                    continue
                break
        for sec, k, t in inv:
            if sec.startswith("Armor") and "being worn" not in t and "cursed" not in t.replace("uncursed", ""):
                c = g.log.cursor
                g.press("W")
                if isinstance(g.need, YnNeed):
                    g.press(k)
                self.resolve()
                self.log("wear %s: %s" % (t, self.msgs_since(c)))

    def throw_at_e(self, h: tuple[int, int]) -> bool:
        o = self.g.obs
        if self.time() < self.no_throw_until:
            return False
        for (dx, dy), key in DIRS.items():
            for r in range(1, 7):
                x, y = h[0] + dx * r, h[1] + dy * r
                if not (0 <= x < 80 and 1 <= y < 21):
                    break
                c = o.cell(x, y)
                if c.char == "e" and not (o.fact(x, y) & Fact.DETECTED):
                    if r < 2:
                        # back off one square, then throw next tick
                        for (bx, by) in [(-dx, -dy), (-dx, 0), (0, -dy), (-dy, dx), (dy, -dx)]:
                            if (bx, by) == (0, 0):
                                continue
                            q = (h[0] + bx, h[1] + by)
                            if self.can_step(h, q) and not self.is_monster(*q):
                                self.log("backing off from e")
                                return self.step_to(q)
                        break
                    return self.throw_dagger(key, (x, y))
                if not self.passable(x, y) or self.is_monster(x, y) or c.char in "+":
                    break
        return False

    def throw_dagger(self, key: str, at: tuple[int, int]) -> bool:
        g = self.g
        inv = self.inventory()
        letter = None
        for sec, k, t in inv:
            if "dagger" in t and "weapon in" not in t and "wielded" not in t.replace("not wielded", ""):
                letter = k
                break
        if letter is None:
            self.no_throw_until = self.time() + 200
            return False
        c = g.log.cursor
        g.press("t")
        if isinstance(g.need, YnNeed):
            g.press(letter)
        if isinstance(g.need, KeyNeed) and g.need.kind == "direction":
            g.press(key)
        self.resolve()
        self.log("throw dagger %s at %s: %s" % (key, at, " | ".join(self.msgs_since(c))[:150]))
        self.want_dagger = True
        return True

    def n20(self) -> int:
        return max(1, min(20, self.turn_cap - self.time()))

    def want_down(self) -> bool:
        s = self.g.obs.stats
        hp, mhp = s.hp or 1, s.hp_max or 1
        depth, xl = s.depth or 1, s.xl or 1
        return hp >= mhp * 0.7 and depth + 1 <= max(xl + 1, 4)

    def pickup_food(self) -> None:
        g = self.g
        c = g.log.cursor
        g.press(",")
        for _ in range(6):
            need = g.need
            if isinstance(need, MenuNeed):
                rows = [r for r in g.menu_rows() if r.selectable and (is_food(r.text) or "dagger" in r.text)]
                g.select(rows)
            elif isinstance(need, YnNeed) and "Pick up" in need.prompt:
                g.press("y" if is_food(need.prompt) or "dagger" in need.prompt else "n")
            else:
                break
        self.resolve()
        self.log("pickup: " + " | ".join(self.msgs_since(c))[:150])
        self.no_food = False

    def down_here(self, h: tuple[int, int]) -> bool:
        d = self.lvl().get("down")
        return d is not None and (d[0], d[1]) == h

    def go_toward(self, h: tuple[int, int], goal: tuple[int, int],
                  limit: int = 10000) -> bool:
        dist, prev = self.dijkstra(h)
        if goal not in dist or dist[goal] > limit:
            return False
        nxt = self.first_step(prev, h, goal)
        if self.is_monster(*nxt):
            if nxt in self.peaceful:
                self.g.keys("ms")
                self.resolve()
                return True
            self.attack(nxt)
            return True
        self.step_to(nxt)
        return True

    def explore(self, h: tuple[int, int], lv: dict[str, Any]) -> bool:
        o = self.g.obs
        if self.time() < self.no_explore_until:
            return False
        visited = {(v[0], v[1]) for v in lv["visited"]}
        dist, prev = self.dijkstra(h)
        best: tuple[int, tuple[int, int]] | None = None
        for p, d in dist.items():
            if p == h or p in visited or self.bad_targets.get(p, 0) >= 3:
                continue
            if o.cell(*p).char == "^":
                continue
            unk = False
            for q in self.neighbors(*p):
                if o.cell(*q).char == " ":
                    unk = True
                    break
            if not unk:
                continue
            if best is None or d < best[0]:
                best = (d, p)
        if best is None:
            return False
        goal = best[1]
        self.decision = "explore->%s" % (goal,)
        self.last_goal = goal
        nxt = self.first_step(prev, h, goal)
        if self.debug:
            self.log("explore h=%s goal=%s d=%d nxt=%s" % (h, goal, best[0], nxt))
        if self.is_monster(*nxt):
            if nxt in self.peaceful:
                self.bad_targets[goal] = self.bad_targets.get(goal, 0) + 1
                self.g.keys("ms")
                self.resolve()
                return True
            self.attack(nxt)
            return True
        if not self.step_to(nxt):
            self.bad_targets[goal] = self.bad_targets.get(goal, 0) + 1
        return True

    def search_somewhere(self, h: tuple[int, int], lv: dict[str, Any]) -> None:
        o = self.g.obs
        searched: dict[str, int] = lv["searched"]
        dist, prev = self.dijkstra(h)
        best: tuple[float, tuple[int, int]] | None = None
        for p, d in dist.items():
            key = "%d,%d" % p
            n = searched.get(key, 0)
            if n >= 30:
                continue
            walls = 0
            for q in self.neighbors(*p):
                if o.cell(*q).char in " |-":
                    walls += 1
            if walls < 3:
                continue
            blanks = 0
            for yy in range(max(1, p[1] - 4), min(21, p[1] + 5)):
                for xx in range(max(0, p[0] - 8), min(80, p[0] + 9)):
                    if o.cell(xx, yy).char == " ":
                        blanks += 1
            score = d * 0.5 + n * 2 - (10 if walls >= 6 else 0) - (3 if p == h else 0) \
                - blanks / 8.0
            if best is None or score < best[0]:
                best = (score, p)
        if best is None:
            self.log("nothing to search; waiting")
            self.g.count("s", self.n20())
            self.resolve()
            return
        p = best[1]
        sg = self.search_goal
        if sg is not None and sg in dist and searched.get("%d,%d" % sg, 0) < 30 \
                and sg != p and self.time() - self.search_goal_t < 150:
            p = sg
        else:
            self.search_goal = p
            self.search_goal_t = self.time()
        self.decision = "search->%s" % (p,)
        if p == h:
            self.g.count("s", 10)
            self.resolve()
            key = "%d,%d" % p
            searched[key] = searched.get(key, 0) + 10
            # newly revealed things become frontier; forget bad targets
            self.bad_targets = {k: v for k, v in self.bad_targets.items() if v >= 99}
            self.blocked_edges.clear()
            return
        nxt = self.first_step(prev, h, p)
        if self.is_monster(*nxt):
            self.attack(nxt) if nxt not in self.peaceful else self.g.keys("ms")
            self.resolve()
            return
        if not self.step_to(nxt):
            searched["%d,%d" % p] = 99

    def run(self) -> None:
        g = self.g
        n = 0
        try:
            while True:
                n += 1
                t = self.time()
                if t >= self.turn_cap:
                    self.log("turn cap reached")
                    break
                if t - self.start_time >= self.max_turns:
                    break
                if time.time() - self.t0 > self.wall or n > self.max_ticks:
                    break
                before = self.g.obs.hero
                self.decision = "?"
                self.tick()
                self.trace.append("T%d HP%s %s->%s [%s] %s" % (self.time(), self.g.obs.stats.hp, before, self.g.obs.hero, self.decision,
                                                     " | ".join(m.text for m in self.g.log.last(2))[:120]))
                self.trace = self.trace[-40:]
                self.positions.append(self.g.obs.hero)
                self.positions = self.positions[-40:]
                if len(self.positions) == 40 and len(set(self.positions)) <= 3 \
                        and self.time() - self.stuck_reported > 60:
                    self.stuck_reported = self.time()
                    self.log("STUCK? trace:\n  " + "\n  ".join(self.trace[-6:]))
                    self.positions = []
                    self.blocked_edges.clear()
                    self.bad_targets.clear()
                    if self.last_goal is not None:
                        self.bad_targets[self.last_goal] = 99
                    self.no_explore_until = self.time() + 100
                    if any("[descend]" in t or "[level]" in t for t in self.trace[-6:]):
                        self.avoid_down_until = self.time() + 300
                        self.log("descend path not working; exploring for 300 turns")
                if n % 50 == 0:
                    self.save()
        except GameOver:
            self.log("GAME OVER; trace:\n  " + "\n  ".join(self.trace[-25:]))
        except Stop as e:
            self.log("STOP %s" % e)
        finally:
            self.save()
        print("ending:", g.ending)
        print(g.screen())


def main(game: Game) -> None:
    Bot(game).run()
