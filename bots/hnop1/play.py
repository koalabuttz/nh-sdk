"""hnop1 autopilot: fight, eat, pray, explore, descend.

Run with: nhsdk run hnop1 bots/hnop1/play.py
Budget per run is set by TURN_BUDGET / ACTION_BUDGET below.
"""

from __future__ import annotations

import json
import re
from collections import deque
from pathlib import Path
from typing import Any

from nhsdk import (
    AckNeed, Fact, Game, GameOver, KeyNeed, LineNeed, MenuNeed, PositionNeed,
    YnNeed, here, look, settle, travel, travel_to,
)

TURN_BUDGET = 5000
ACTION_BUDGET = 6000
TURN_CAP = 5000

STATE_FILE = Path(__file__).with_name("state.json")
LOG_FILE = Path(__file__).with_name("events.log")

DIRS: dict[tuple[int, int], str] = {
    (-1, 0): "h", (1, 0): "l", (0, -1): "k", (0, 1): "j",
    (-1, -1): "y", (1, -1): "u", (-1, 1): "b", (1, 1): "n",
}
MON_CHARS = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ@&';:")
ITEM_CHARS = set(")[%?/=!(\"*$,")
NEVER_MELEE = ("floating eye", "gas spore", "cockatrice",
               "chickatrice", "blue jelly", "spotted jelly")
SAFE_CORPSES = (
    "jackal", "coyote", "fox", "newt", "sewer rat", "giant rat", "gnome",
    "gnome lord", "gnome king", "dwarf", "hobbit", "hill orc", "Mordor orc",
    "Uruk-hai", "orc shaman", "gecko", "iguana", "lichen", "wolf", "rothe",
    "giant ant", "fire ant", "floating eye", "pony", "jackalwere",
    "brown mold", "red mold", "lizard", "owlbear", "dwarf lord", "goblin",
    "hobgoblin", "bugbear", "orc", "werewolf",
)
BAD_CORPSE_WORDS = ("were", "kobold", "cockatrice", "chickatrice", "human",
                    "elf", "dog", "kitten", "cat", "bat", "nymph", "Medusa",
                    "green slime", "yellow mold", "soldier ant", "killer bee",
                    "giant beetle", "snake", "spider", "centipede", "tengu",
                    "lichen corpse (rotten", "homunculus", "violet fungus")


FOOD_RE = re.compile(r"\b(?:food ration|cram ration|lembas wafer|biscuit|apple|"
                     r"oranges?|bananas?|carrots?|melons?|pancakes?|"
                     r"fortune cookies?|candy bars?|K-ration|C-ration|eggs?|"
                     r"meatballs?|meat sticks?|kelp fronds?|apples|"
                     r"food rations|cram rations|lembas wafers)\b(?! gem)")
NOT_FOOD = ("gem", "glass", "stone", "potion", "ring", "wand", "scroll",
            "spellbook", "amulet", "tin opener")


ARMOR_SLOTS: dict[str, re.Pattern[str]] = {
    "helmet": re.compile(r"orcish helm|iron skull cap|dwarvish iron helm|"
                         r"hard hat|elven leather helm|leather hat"),
    "boots": re.compile(r"walking shoes|jackboots|hard shoes|low boots|"
                        r"high boots|iron shoes"),
    "cloak": re.compile(r"hooded cloak|coarse mantelet|faded pall|"
                        r"leather cloak|dwarvish cloak|orcish cloak|"
                        r"elven cloak|tattered cape|opera cloak|"
                        r"ornamental cope|piece of cloth"),
    "body": re.compile(r"ring mail|scale mail|chain mail|splint mail|"
                       r"banded mail|plate mail|mithril|leather armor|"
                       r"studded leather|leather jacket|bronze plate"),
}


class Bot:
    def __init__(self, game: Game) -> None:
        self.g = game
        st: dict[str, Any] = {}
        if STATE_FILE.exists():
            st = json.loads(STATE_FILE.read_text())
        if st.get("character") != game.character:
            st = {"character": game.character, "last_prayer": -10000,
                  "levels": {}, "events": []}
        if st.get("ver") != 2:
            for lv in st.get("levels", {}).values():
                lv["seen"] = []
                lv["searched"] = []
            st["ver"] = 2
        self.st = st
        self.events: list[str] = []
        self.fail_targets: dict[tuple[int, int], int] = {}
        self.no_attack: dict[tuple[int, int], int] = {}
        self.kills = 0
        self.last_kill: tuple[str, int] | None = None
        self.stuck = 0
        self.pending_corpse: tuple[int, int] | None = None
        self._mon_cells: set[tuple[int, int]] = set()
        self.hp_logged = -1
        self.elb_hp = 0
        self.door_tries: dict[tuple[int, int], int] = {}
        self.doors: set[tuple[int, int]] = set()
        self.doors_level = ''
        self.stuck_boulders: set[tuple[int, int]] = set()
        self.want_trap = False
        self.look_cache: dict[tuple[int, int, str], tuple[int, bool]] = {}
        self.inedible: set[str] = set()
        self.stairs_tries = 0
        self.search_fail: dict[tuple[int, int], int] = {}
        self.attempts: dict[tuple[int, int], int] = {}

    # ------------------------------------------------------------ utils
    def ev(self, s: str) -> None:
        t = self.turn()
        line = "T%s D%s %s" % (t, self.g.obs.stats.depth, s)
        self.events.append(line)
        print(line)

    def turn(self) -> int:
        t = self.g.obs.stats.time
        return t if t is not None else 0

    def save(self) -> None:
        STATE_FILE.write_text(json.dumps(self.st))
        with LOG_FILE.open("a") as f:
            for e in self.events:
                f.write(e + "\n")
        self.events = []

    def lvl(self) -> dict[str, Any]:
        o = self.g.obs.stats
        key = str(o.level)
        levels: dict[str, Any] = self.st["levels"]
        if key not in levels:
            levels[key] = {"seen": [], "searched": [], "arrived": self.turn()}
        d: dict[str, Any] = levels[key]
        return d

    def seen_set(self) -> set[tuple[int, int]]:
        return {(a[0], a[1]) for a in self.lvl()["seen"]}

    def mark_seen(self, cells: list[tuple[int, int]]) -> None:
        s = self.seen_set()
        for (x, y) in cells:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    s.add((x + dx, y + dy))
        self.lvl()["seen"] = [list(p) for p in s]

    # ------------------------------------------------------------ prompts
    def handle_need(self) -> bool:
        """Get back to the command prompt. False if the game closed."""
        g = self.g
        for _ in range(40):
            need = g.need
            if need is None:
                return False
            if g.at_command:
                return True
            if isinstance(need, AckNeed):
                g.ack()
            elif isinstance(need, YnNeed):
                p = need.prompt
                self.ev("PROMPT: " + p)
                if "Really attack" in p:
                    g.press("n")
                elif "Really step" in p and self.want_trap and \
                        ("trap door" in p or "hole" in p):
                    g.press("y")
                elif "vapor cloud" in p:
                    g.press("y")
                elif "Continue eating" in p:
                    g.press("n")
                elif "possessions identified" in p or "see what you had" in p \
                        or "attributes" in p or "vanquished" in p \
                        or "conduct" in p or "dungeon overview" in p:
                    g.press("n")
                elif need.choices and "y" in need.choices and (
                        "Die?" in p):
                    g.press("n")
                else:
                    g.cancel()
            elif isinstance(need, MenuNeed):
                if need.mode == "none":
                    g.select([])
                else:
                    self.ev("MENU cancel: " + g.text()[:200].replace("\n", "|"))
                    g.cancel()
            else:
                self.ev("cancel need %s" % (need,))
                g.cancel()
        return g.at_command

    # ------------------------------------------------------------ inventory
    def inventory(self) -> list[tuple[str, str]]:
        g = self.g
        g.press("i")
        items: list[tuple[str, str]] = []
        need = g.need
        if isinstance(need, (MenuNeed, AckNeed)):
            for line in g.text().split("\n"):
                m = re.match(r"^([a-zA-Z$]) - (.*)$", line)
                if m:
                    items.append((m.group(1), m.group(2)))
        self.handle_need()
        return items

    # ------------------------------------------------------------ map
    def monsters(self) -> list[tuple[int, int, str]]:
        o = self.g.obs
        out = []
        rows = o.rows()
        for y in range(21):
            for x in range(80):
                c = rows[y][x]
                if c in MON_CHARS:
                    f = o.fact(x, y)
                    if f & (Fact.HERO | Fact.PET | Fact.STATUE):
                        continue
                    out.append((x, y, c))
        return out

    def passable(self, x: int, y: int) -> bool:
        cell = self.g.obs.cell(x, y)
        c = cell.char
        if c in ".<>_{^" or c in ITEM_CHARS:
            return True
        if c == "#":
            return cell.color not in ("green", "cyan")
        if c in "|-":
            return cell.color in ("brown", "yellow")  # open door
        if c == "+":
            return cell.color in ("brown", "yellow")  # closed door
        if c in MON_CHARS or c == "I":
            return True
        if c in "`0":
            return (x, y) not in self.stuck_boulders
        return False

    def is_door(self, x: int, y: int) -> bool:
        cell = self.g.obs.cell(x, y)
        if cell.char in "|-+" and cell.color in ("brown", "yellow"):
            self.doors.add((x, y))
            return True
        return (x, y) in self.doors

    def neighbors(self, x: int, y: int) -> list[tuple[int, int]]:
        out = []
        for (dx, dy) in DIRS:
            nx, ny = x + dx, y + dy
            if not (0 <= nx < 80 and 1 <= ny < 21):
                continue
            if not self.passable(nx, ny):
                continue
            if dx != 0 and dy != 0 and (self.is_door(x, y) or self.is_door(nx, ny)):
                continue
            out.append((nx, ny))
        return out

    def bfs(self, start: tuple[int, int]) -> dict[tuple[int, int], tuple[int, int] | None]:
        prev: dict[tuple[int, int], tuple[int, int] | None] = {start: None}
        lvkey = str(self.g.obs.stats.level)
        if self.doors_level != lvkey:
            self.doors_level = lvkey
            self.doors = {(a[0], a[1]) for a in self.lvl().get("doors", [])}
        self._mon_cells = {(mx, my) for (mx, my, _c) in self.monsters()}
        q = deque([start])
        rows = self.g.obs.rows()
        while q:
            cur = q.popleft()
            if cur != start and rows[cur[1]][cur[0]] == "+":
                continue  # do not path through closed doors
            for n in self.neighbors(*cur):
                if n in self._mon_cells:
                    continue
                if rows[n[1]][n[0]] == "^":
                    continue
                if n not in prev:
                    if rows[n[1]][n[0]] == "^" :
                        # allow but do not expand traps beyond (travel avoids)
                        pass
                    prev[n] = cur
                    q.append(n)
        return prev

    def path_to(self, prev: dict[tuple[int, int], tuple[int, int] | None],
                t: tuple[int, int]) -> list[tuple[int, int]]:
        out = []
        cur: tuple[int, int] | None = t
        while cur is not None:
            out.append(cur)
            cur = prev[cur]
        out.reverse()
        return out

    # ------------------------------------------------------------ actions
    def pray(self) -> bool:
        g = self.g
        self.ev("PRAYING hp=%s/%s hunger=%s" % (g.obs.stats.hp, g.obs.stats.hp_max,
                                               g.obs.stats.hunger))
        c = g.log.cursor
        g.press("#")
        if isinstance(g.need, LineNeed):
            g.type("pray")
        if isinstance(g.need, YnNeed):
            g.press("y")
        self.handle_need()
        self.st["last_prayer"] = self.turn()
        said = " / ".join(m.text for m in g.log.since(c))
        self.ev("prayer: " + said[:300])
        return True

    def can_pray(self, gap: int = 800) -> bool:
        t = self.turn()
        lp: int = self.st["last_prayer"]
        if lp < 0:
            return t > 110
        return t - lp > gap

    def eat_from_inventory(self) -> bool:
        inv = self.inventory()
        foods = [(k, v) for k, v in inv
                 if FOOD_RE.search(v) and "corpse" not in v
                 and not any(w in v for w in NOT_FOOD)
                 and k not in self.inedible]
        if not foods:
            return False
        # prefer small items
        foods.sort(key=lambda kv: 1 if "food ration" in kv[1] else 0)
        k, v = foods[0]
        g = self.g
        g.press("e")
        need = g.need
        while isinstance(need, YnNeed) and "here; eat it" in need.prompt:
            g.press("n")
            need = g.need
        if isinstance(need, YnNeed):
            try:
                g.press(k)
            except Exception as e:  # noqa
                self.ev("eat err %s" % e)
        c = g.log.cursor
        self.handle_need()
        if any("cannot eat" in m.text for m in g.log.since(c)) or \
                any("cannot eat" in m.text for m in g.log.last(3)):
            self.inedible.add(k)
            self.ev("cannot eat %s" % v)
            return False
        self.ev("ate %s" % v)
        return True

    def try_eat_corpse_here(self) -> bool:
        """At a corpse we just killed: eat it if safe and not satiated."""
        g = self.g
        if g.obs.stats.hunger in ("Satiated",):
            return False
        g.press("e")
        ate = False
        for _ in range(6):
            need = g.need
            if isinstance(need, YnNeed) and "eat it?" in need.prompt:
                p = need.prompt
                m = re.search(r"There (?:is|are) (.*?) here; eat", p)
                what = m.group(1) if m else p
                ok = ("corpse" in what and
                      any(re.search(r"\b%s corpse" % re.escape(s), what) for s in SAFE_CORPSES)
                      and not any(b in what for b in ("were",)))
                if ok and not ate:
                    g.press("y")
                    ate = True
                    self.ev("eating " + what)
                    break
                g.press("n")
            else:
                break
        if isinstance(g.need, YnNeed) and "What do you want to eat" in g.need.prompt:
            g.cancel()
        self.handle_need()
        return ate

    def attack(self, x: int, y: int, ch: str) -> bool:
        g = self.g
        hx, hy = g.obs.hero or (0, 0)
        r = look(g, x, y)
        txt = r.text
        self.handle_need()
        low = txt.lower()
        if "peaceful" in low or "tame" in low:
            self.no_attack[(x, y)] = self.turn()
            return False
        gas_ok = "gas spore" in low and (g.obs.stats.hp or 0) > 27 and not any(
            c == "@" and max(abs(mx - x), abs(my - y)) <= 3
            for (mx, my, c) in self.monsters())
        if any(n in low for n in NEVER_MELEE) and not gas_ok:
            if "floating eye" in low and self.throw_dagger(x - hx, y - hy):
                return True
            self.no_attack[(x, y)] = self.turn()
            return False
        if "statue" in low or "remembered" in low:
            return False
        d = DIRS[(x - hx, y - hy)]
        mk0 = g.mark()
        c = g.log.cursor
        g.keys("F" + d)
        self.handle_need()
        said = [m.text for m in g.log.since(c)]
        name = re.sub(r"^.\s+", "", txt.split("\n")[0])[:40]
        for s in said:
            mk = re.search(r"You (?:kill|destroy) (?:the |it)(.*?)!", s)
            if mk:
                self.kills += 1
                self.last_kill = (mk.group(1).strip(), self.turn())
                self.ev("killed %s" % mk.group(1))
                if (x, y) != (hx, hy):
                    self.pending_corpse = (x, y)
        if not g.since(mk0).took_time and not said:
            self.no_attack[(x, y)] = self.turn()
            self.ev("attack on %s failed silently" % name)
            return False
        return True

    def engage(self) -> bool:
        g = self.g
        hero = g.obs.hero
        if hero is None:
            return False
        cands = []
        for (x, y, c) in self.monsters():
            d = max(abs(x - hero[0]), abs(y - hero[1]))
            if d <= 1 or d > 7 or c in "Ie":
                continue
            key = (x, y, c)
            info = self.look_cache.get(key)
            if info is None or self.turn() - info[0] > 30:
                lk = look(g, x, y)
                self.handle_need()
                low = lk.text.lower()
                bad = ("peaceful" in low or "tame" in low
                       or any(n in low for n in NEVER_MELEE)
                       or "statue" in low or "shopkeeper" in low)
                info = (self.turn(), bad)
                self.look_cache[key] = info
            if not info[1]:
                cands.append((d, x, y))
        if not cands:
            return False
        cands.sort()
        _d, mx, my = cands[0]
        prev = self.bfs(hero)
        goals = [p for p in prev if max(abs(p[0] - mx), abs(p[1] - my)) == 1]
        if not goals:
            return False
        goals.sort(key=lambda p: len(self.path_to(prev, p)))
        path = self.path_to(prev, goals[0])
        if len(path) < 2:
            return False
        r = self.walk(path[:3])
        return r != "no_progress"

    def throw_dagger(self, dx: int, dy: int) -> bool:
        g = self.g
        inv = self.inventory()
        dag = [k for k, v in inv if "dagger" in v and "wielded" not in v
               and "weapon in" not in v]
        if not dag:
            return False
        c = g.log.cursor
        g.press("t")
        need = g.need
        if not (isinstance(need, YnNeed) and need.letters and dag[0] in need.letters):
            self.handle_need()
            return False
        g.press(dag[0])
        if isinstance(g.need, KeyNeed) and g.need.kind == "direction":
            g.press(DIRS[(dx, dy)])
        self.handle_need()
        said = " / ".join(m.text for m in g.log.since(c))
        self.ev("threw dagger: " + said[:120])
        for m in g.log.since(c):
            mk = re.search(r"You (?:kill|destroy) (?:the |it)(.*?)!", m.text)
            if mk:
                self.kills += 1
        return True

    def elbereth(self) -> None:
        g = self.g
        self.ev("engraving Elbereth")
        c0 = g.log.cursor
        g.press("E")
        need = g.need
        if isinstance(need, YnNeed):
            g.press("-")
        for _ in range(5):
            need = g.need
            if isinstance(need, YnNeed) and "add to the current" in need.prompt:
                g.press("n")
            elif isinstance(need, YnNeed) and "Do you want to" in need.prompt:
                g.press("n")
            elif isinstance(need, AckNeed):
                g.ack()
            elif isinstance(need, LineNeed):
                g.type("Elbereth")
                break
            else:
                break
        self.handle_need()
        self.ev("engrave: " + " / ".join(m.text for m in g.log.since(c0))[:200])

    # ------------------------------------------------------------ explore
    def frontier_target(self) -> tuple[tuple[int, int], list[tuple[int, int]]] | None:
        o = self.g.obs
        hero = o.hero
        if hero is None:
            return None
        rows = o.rows()
        seen = self.seen_set()
        prev = self.bfs(hero)
        best: tuple[int, tuple[int, int]] | None = None
        for (x, y) in prev:
            if (x, y) == hero:
                continue
            if self.fail_targets.get((x, y), 0) >= 2:
                continue
            fr = False
            for (dx, dy) in DIRS:
                nx, ny = x + dx, y + dy
                if 0 <= nx < 80 and 1 <= ny < 21 and rows[ny][nx] == " " \
                        and (nx, ny) not in seen:
                    fr = True
                    break
            if rows[y][x] == "+":
                fr = True  # closed door: worth opening
            if not fr:
                continue
            dist = len(self.path_to(prev, (x, y)))
            if best is None or dist < best[0]:
                best = (dist, (x, y))
        if best is None:
            return None
        return best[1], self.path_to(prev, best[1])

    def search_target(self) -> tuple[int, int] | None:
        o = self.g.obs
        hero = o.hero
        if hero is None:
            return None
        rows = o.rows()
        prev = self.bfs(hero)
        searched = [(a[0], a[1]) for a in self.lvl()["searched"]]
        best: tuple[float, tuple[int, int]] | None = None
        for (x, y) in prev:
            if not (rows[y][x] in ".#" or rows[y][x] in ITEM_CHARS
                    or self.is_door(x, y)):
                continue
            if any(abs(x - sx) <= 1 and abs(y - sy) <= 1 for sx, sy in searched):
                continue
            # count blank squares nearby (unexplored space)
            blank = 0
            for yy in range(max(1, y - 4), min(21, y + 5)):
                for xx in range(max(0, x - 8), min(80, x + 9)):
                    if rows[yy][xx] == " ":
                        blank += 1
            # must be next to a wall or rock
            adj_wall = sum(1 for (dx, dy) in DIRS
                           if 0 <= x + dx < 80 and 1 <= y + dy < 21
                           and rows[y + dy][x + dx] in " |-")
            if adj_wall == 0:
                continue
            npass = len(self.neighbors(x, y))
            dead_end = 30 if rows[y][x] == "#" and npass <= 1 else 0
            if self.is_door(x, y):
                outside = sum(1 for (dx, dy) in DIRS
                              if 0 <= x + dx < 80 and 1 <= y + dy < 21
                              and rows[y + dy][x + dx] == " ")
                if outside >= 2:
                    dead_end += 40
            dist = len(self.path_to(prev, (x, y)))
            score = blank + dead_end - dist * 0.5
            if best is None or score > best[0]:
                best = (score, (x, y))
        return best[1] if best else None

    def go(self, x: int, y: int, path: list[tuple[int, int]] | None) -> str:
        g = self.g
        self.attempts[(x, y)] = self.attempts.get((x, y), 0) + 1
        if self.attempts[(x, y)] > 8:
            self.fail_targets[(x, y)] = 5
            self.ev("giving up on target %s" % ((x, y),))
        hero = g.obs.hero
        if hero is not None and max(abs(hero[0] - x), abs(hero[1] - y)) == 1:
            d = DIRS[(x - hero[0], y - hero[1])]
            c = g.log.cursor
            g.press(d)
            said = [m.text for m in g.log.since(c)]
            self.handle_need()
            if any("locked" in s for s in said):
                self.kick(d)
            res = "arrived" if g.obs.hero == (x, y) else "stepped"
            if g.obs.hero == hero:
                res = "no_progress"
        else:
            r = travel(g, x, y)
            self.handle_need()
            res = r.reason
            if res == "no_progress" and hero is not None and g.obs.hero == hero:
                res = self.manual_step(hero, (x, y))
        h2 = g.obs.hero
        if h2 is not None:
            self.mark_seen([h2])
        return res

    def walk(self, path: list[tuple[int, int]]) -> str:
        """Step along a BFS path one square at a time, recording positions."""
        g = self.g
        tgt = path[-1]
        self.attempts[tgt] = self.attempts.get(tgt, 0) + 1
        if self.attempts[tgt] > 6:
            self.fail_targets[tgt] = 5
        for nxt in path[1:40]:
            hero = g.obs.hero
            if hero is None:
                return "lost"
            if max(abs(nxt[0] - hero[0]), abs(nxt[1] - hero[1])) != 1:
                return "off_path"
            d = DIRS[(nxt[0] - hero[0], nxt[1] - hero[1])]
            hp0 = g.obs.stats.hp or 0
            if g.obs.cell(*nxt).char == "+":
                return self.open_door(d, nxt)
            c = g.log.cursor
            g.press(d)
            said = [m.text for m in g.log.since(c)]
            self.handle_need()
            if any("locked" in x for x in said):
                self.kick(d)
                return "kicked"
            h2 = g.obs.hero
            if h2 is not None:
                self.mark_seen([h2])
            if h2 == hero:
                self.fail_targets[tgt] = self.fail_targets.get(tgt, 0) + 1
                if g.obs.cell(*nxt).char in "`0" or any("boulder" in x for x in said):
                    self.stuck_boulders.add(nxt)
                    self.ev("boulder stuck at %s: %s" % (nxt, " / ".join(said)[:100]))
                if nxt[0] != hero[0] and nxt[1] != hero[1]:
                    # a diagonal refused: one of the squares is a doorway
                    self.doors.add(nxt)
                    self.doors.add(hero)
                    self.lvl()["doors"] = [list(p) for p in self.doors]
                    self.fail_targets[tgt] = 0
                return "no_progress"
            if h2 != nxt:
                return "diverted"
            if self.adjacent_hostiles() or (g.obs.stats.hp or 0) < hp0:
                return "interrupted"
            self.check_floor(said)
        return "arrived" if g.obs.hero == tgt else "partial"

    def manual_step(self, hero: tuple[int, int], tgt: tuple[int, int]) -> str:
        g = self.g
        mons = {(mx, my) for (mx, my, _c) in self.monsters()}
        prev = self.bfs(hero)
        if tgt not in prev:
            return "no_progress"
        path = self.path_to(prev, tgt)
        if len(path) < 2:
            return "no_progress"
        nxt = path[1]
        if nxt in mons:
            # try any other neighbour that is closer and free
            return "no_progress"
        d = DIRS[(nxt[0] - hero[0], nxt[1] - hero[1])]
        g.keys("m" + d)
        self.handle_need()
        if g.obs.hero == hero:
            return "no_progress"
        self.ev("manual step %s" % d)
        return "stepped"

    def in_mines(self) -> bool:
        g = self.g
        if not g.at_command:
            return False
        g.press("#")
        g.type("overview")
        out = ""
        for _ in range(5):
            if isinstance(g.need, (AckNeed, MenuNeed)):
                out += g.text() + "\n"
                if isinstance(g.need, AckNeed):
                    g.ack()
                else:
                    g.select([])
            else:
                break
        self.handle_need()
        section = ""
        for line in out.split("\n"):
            if line and not line.startswith(" "):
                section = line
            if "You are here" in line:
                return "Gnomish Mines" in section
        return False

    def check_floor(self, said: list[str]) -> None:
        hero = self.g.obs.hero
        if hero is not None and any(
                max(abs(x - hero[0]), abs(y - hero[1])) <= 3
                for (x, y, _c) in self.monsters()):
            return
        for x in said:
            if not x.startswith("You see here"):
                continue
            if ("cursed" in x and "uncursed" not in x) or "for sale" in x \
                    or "zorkmid" in x:
                continue
            if re.search(r"\bdaggers?\b", x) and "for sale" not in x:
                self.pickup(re.compile(r"\bdaggers?\b"))
                return
            if FOOD_RE.search(x) and "corpse" not in x and \
                    not any(w in x for w in NOT_FOOD):
                self.pickup(FOOD_RE)
                return
            worn: dict[str, str] = self.st.setdefault("worn", {})
            for slot, rx in ARMOR_SLOTS.items():
                if slot in worn or not rx.search(x):
                    continue
                if slot == "body" and "cloak" in worn:
                    continue
                self.pickup(rx)
                self.wear(slot, rx)
                return

    def wear(self, slot: str, rx: re.Pattern[str]) -> None:
        g = self.g
        inv = self.inventory()
        cand = [k for k, v in inv if rx.search(v) and "being worn" not in v]
        if not cand:
            return
        c = g.log.cursor
        g.press("W")
        need = g.need
        if isinstance(need, YnNeed) and need.letters is not None \
                and cand[0] in need.letters:
            g.press(cand[0])
        else:
            g.cancel()
        self.handle_need()
        said = " / ".join(m.text for m in g.log.since(c))
        self.ev("wear %s: %s" % (slot, said[:150]))
        inv = self.inventory()
        for k, v in inv:
            if k == cand[0] and "being worn" in v:
                self.st.setdefault("worn", {})[slot] = v

    def pickup(self, rx: re.Pattern[str]) -> None:
        g = self.g
        c = g.log.cursor
        g.press(",")
        need = g.need
        if isinstance(need, MenuNeed):
            rows = [r for r in g.menu_rows() if r.selectable and rx.search(r.text)
                    and "corpse" not in r.text]
            g.select(rows)
        self.handle_need()
        self.ev("pickup: " + " / ".join(m.text for m in g.log.since(c))[:150])

    def open_door(self, d: str, at: tuple[int, int]) -> str:
        g = self.g
        c = g.log.cursor
        g.press("o")
        if isinstance(g.need, KeyNeed) and g.need.kind == "direction":
            g.press(d)
        self.handle_need()
        said = " / ".join(m.text for m in g.log.since(c))
        self.ev("open door %s: %s" % (at, said[:120]))
        if "locked" in said:
            self.kick(d)
        if g.obs.cell(*at).char == "+":
            self.door_tries[at] = self.door_tries.get(at, 0) + 1
            if self.door_tries[at] > 12:
                self.fail_targets[at] = 5
        return "door"

    def kick(self, d: str) -> None:
        g = self.g
        for _ in range(8):
            c = g.log.cursor
            g.press("^D")
            if isinstance(g.need, KeyNeed) and g.need.kind == "direction":
                g.press(d)
            self.handle_need()
            said = " ".join(m.text for m in g.log.since(c))
            self.ev("kick: " + said[:100])
            if "WHAMM" not in said:
                break
            if any(m for m in self.adjacent_hostiles()):
                break

    def adjacent_hostiles(self) -> list[tuple[int, int, str]]:
        hero = self.g.obs.hero
        if hero is None:
            return []
        out = []
        for (x, y, c) in self.monsters():
            if max(abs(x - hero[0]), abs(y - hero[1])) == 1:
                t = self.no_attack.get((x, y))
                if t is not None and self.turn() - t < 3:
                    continue
                out.append((x, y, c))
        return out

    # ------------------------------------------------------------ main loop
    def want_descend(self) -> bool:
        s = self.g.obs.stats
        depth = s.depth or 1
        xl = s.xl or 1
        hp, hpm = s.hp or 0, s.hp_max or 1
        if hp < 0.8 * hpm:
            return False
        lv = self.lvl()
        on_level = self.turn() - int(lv.get("arrived", 0))
        if xl >= depth:
            return True
        if on_level > 1200 and xl + 1 >= depth:
            return True
        if on_level > 1500:
            return True
        return False

    def step(self) -> str:
        g = self.g
        if not self.handle_need():
            return "closed"
        s = g.obs.stats
        hp, hpm = s.hp or 0, s.hp_max or 1
        # emergency
        adj0 = self.adjacent_hostiles()
        elb_possible = bool(adj0) and not any(c in "@AH" for (_x, _y, c) in adj0)
        if (hp < 6 or hp * 7 < hpm) and (self.can_pray(500) or (
                self.can_pray(250) and not elb_possible)):
            self.pray()
            return "prayed"
        if (s.hunger in ("Weak", "Fainting", "Fainted") and self.can_pray(700)) or \
                (s.hunger in ("Fainting", "Fainted") and self.can_pray(300)):
            self.pray()
            return "prayed"
        if hp * 2 < hpm and self.hp_logged != self.turn():
            self.hp_logged = self.turn()
            self.ev("low hp %d/%d" % (hp, hpm))
        adj = self.adjacent_hostiles()
        hero0 = g.obs.hero
        elb = self.st.get("elb")
        on_elb = elb is not None and hero0 is not None and list(hero0) == elb[:2] \
            and str(s.level) == elb[2]
        if adj and hp * 5 < hpm * 2 and hero0 is not None \
                and list(hero0) in self.lvl().get("up", []) and (s.depth or 1) > 1 \
                and not self.can_pray(250):
            cur = g.log.cursor
            g.press("<")
            self.handle_need()
            self.ev("fled upstairs: " + " / ".join(m.text for m in g.log.since(cur))[:80])
            return "fled"
        elb_ok = bool(adj) and not any(c in "@AH" for (_x, _y, c) in adj)
        if adj and elb_ok and hp * 5 < hpm * 2 and not on_elb:
            self.elbereth()
            self.elb_hp = g.obs.stats.hp or 0
            if hero0 is not None:
                self.st["elb"] = [hero0[0], hero0[1], str(s.level)]
            return "elbereth"
        if on_elb and hp * 10 < hpm * 7 and not (adj and hp < self.elb_hp):
            self.elb_hp = hp
            g.keys("ms")
            self.handle_need()
            return "elb_rest"
        if on_elb and adj and hp < self.elb_hp:
            self.ev("Elbereth not holding (hp %d < %d): fighting" % (hp, self.elb_hp))
            self.st["elb"] = None
        for (x, y, c) in adj:
            if self.attack(x, y, c):
                return "fight"
        pc = self.pending_corpse
        if pc is not None:
            self.pending_corpse = None
            if s.hunger != "Satiated" and self.last_kill and \
                    any(self.last_kill[0] == n for n in SAFE_CORPSES):
                hero = g.obs.hero
                if hero and max(abs(pc[0] - hero[0]), abs(pc[1] - hero[1])) == 1 \
                        and g.obs.cell(*pc).char == "%":
                    self.go(pc[0], pc[1], None)
                    if g.obs.hero == pc:
                        self.try_eat_corpse_here()
                        return "ate"
        if s.hunger in ("Hungry", "Weak", "Fainting"):
            if not self.eat_from_inventory():
                if s.hunger != "Hungry" and self.can_pray():
                    self.pray()
            else:
                return "ate"
        # engage visible hostiles nearby (ranged attackers otherwise shoot us)
        if hp >= 0.5 * hpm:
            eng = self.engage()
            if eng:
                return "engage"
        # rest if hurt and nothing around
        vis = [m for m in self.monsters()]
        if hp < 0.65 * hpm and not vis:
            g.count("s", 20)
            self.handle_need()
            return "rest"
        # descend?
        hero = g.obs.hero
        rows = g.obs.rows()
        lv = self.lvl()
        blocked = [tuple(b) for b in lv.get("blocked_down", [])]
        allg = lv.setdefault("all_down", [])
        for d in g.obs.find(">"):
            if list(d) not in allg:
                allg.append(list(d))
        downs = [d for d in g.obs.find(">") if d not in blocked]
        if hero is not None and list(hero) in allg and hero not in blocked:
            downs = [hero]
        elif hero is not None and downs:
            hx0, hy0 = hero
            downs.sort(key=lambda d: max(abs(d[0] - hx0), abs(d[1] - hy0)))
        if downs:
            lv["down"] = list(downs[0])
        elif lv.get("down"):
            downs = [(lv["down"][0], lv["down"][1])]
        elif not lv.get("probe_t") or self.turn() - int(lv["probe_t"]) > 50:
            lv["probe_t"] = self.turn()
            rt = travel_to(g, ">")
            self.handle_need()
            ok_here = True
            if rt.target is not None and rt.reason not in ("arrived", "not_found"):
                tch = g.obs.cell(*rt.target).char
                if tch != ">":
                    ok_here = False
                    self.ev("travel_to('>') picked %s showing %r (%s)"
                            % (rt.target, tch, rt.reason))
            if rt.reason == "arrived":
                hr = here(g)
                self.handle_need()
                ok_here = "staircase down" in hr.text or "ladder down" in hr.text
                if not ok_here:
                    self.ev("travel_to('>') said arrived but here() says: %s; "
                            "said: %s" % (hr.text[:80], " / ".join(
                                m.text for m in rt.outcome.messages)[:120]))
            if rt.target is not None and rt.reason != "not_found" \
                    and rt.target not in blocked and ok_here:
                lv["down"] = list(rt.target)
                downs = [rt.target]
                self.ev("stairs found by travel_to at %s (%s)" % (rt.target, rt.reason))
            hero = g.obs.hero
        if downs and self.want_descend() and \
                self.turn() >= int(lv.get("stairs_wait", 0)):
            if hero is not None and rows[hero[1]][hero[0]] != ">" and hero not in downs:
                pass
            tgt = downs[0]
            if hero == tgt or lv.get("on_down"):
                pass
            if hero != tgt:
                r = self.go(tgt[0], tgt[1], None)
                if r == "no_progress":
                    self.fail_targets[tgt] = self.fail_targets.get(tgt, 0) + 1
                self.stairs_tries += 1
                if self.stairs_tries > 25:
                    self.ev("cannot reach stairs at %s; exploring for 150 turns" % (tgt,))
                    lv.pop("down", None)
                    lv["stairs_wait"] = self.turn() + 150
                    self.stairs_tries = 0
                return "to_stairs"
            cur = g.log.cursor
            up_key = str(s.level)
            g.press(">")
            self.handle_need()
            if any("can't go down" in m.text for m in g.log.since(cur)):
                self.ev("no stairs here after all; forgetting %s" % (tgt,))
                lv.pop("down", None)
                return "bad_stairs"
            self.stairs_tries = 0
            h3 = g.obs.hero
            if h3 is not None:
                self.lvl().setdefault("up", []).append(list(h3))
            self.ev("descended: " + " / ".join(m.text for m in g.log.since(cur))[:100])
            up_lv = self.st["levels"].get(up_key, {})
            if not up_lv.get("mines_ok") and self.in_mines() \
                    and (g.obs.stats.xl or 1) < 5:
                self.ev("this is the Gnomish Mines: going back up")
                self.st["levels"].pop(str(g.obs.stats.level), None)
                g.press("<")
                self.handle_need()
                up = self.st["levels"].get(up_key)
                if up is not None:
                    up.setdefault("blocked_down", []).append(list(tgt))
                    up.pop("down", None)
                    up["probe_t"] = self.turn() + 100000
            return "descend"
        # hero standing on > (not displayed)?
        ft = self.frontier_target()
        if ft is not None:
            tgt, path = ft
            r = self.walk(path)
            if r == "no_progress":
                self.fail_targets[tgt] = self.fail_targets.get(tgt, 0) + 1
                self.mark_seen([tgt])
            return "explore"
        if len(lv.get("searched", [])) > 6 and not lv.get("traps_checked"):
            lv["traps_checked"] = True
            for (tx, ty) in g.obs.find("^"):
                lk = look(g, tx, ty)
                self.handle_need()
                self.ev("trap at %s: %s" % ((tx, ty), lk.text[:60]))
                if "trap door" in lk.text or "hole" in lk.text:
                    lv["trapdoor"] = [tx, ty]
        td = lv.get("trapdoor")
        if td and len(lv.get("searched", [])) > 6 and self.want_descend():
            self.want_trap = True
            r2 = travel(g, td[0], td[1])
            self.handle_need()
            self.want_trap = False
            self.ev("to trap door: %s" % r2.reason)
            return "trapdoor"
        if len(lv.get("searched", [])) > 12 and lv.get("blocked_down") \
                and (s.xl or 1) >= 3:
            self.ev("level searched out: taking the Mines stairs")
            lv["mines_ok"] = True
            lv["down"] = lv["blocked_down"][0]
            lv["blocked_down"] = []
            return "unblock"
        st = self.search_target()
        if st is not None:
            hero = g.obs.hero
            if hero != st and hero is not None:
                prev = self.bfs(hero)
                r = "no_progress"
                if st in prev:
                    r = self.walk(self.path_to(prev, st))
                if r == "no_progress":
                    self.search_fail[st] = self.search_fail.get(st, 0) + 1
                    if self.search_fail[st] >= 3:
                        self.lvl()["searched"].append(list(st))
                if g.obs.hero != st:
                    return "to_search"
            rows = g.obs.rows()
            n = 15
            if rows[st[1]][st[0]] == "#" and len(self.neighbors(*st)) <= 1:
                n = 25
            g.count("s", min(n, max(1, TURN_CAP - 21 - self.turn())))
            self.handle_need()
            self.lvl()["searched"].append(list(st))
            # new things may appear: forget seen-blank info near here
            return "search"
        self.ev("nothing left to explore or search: resetting search memory")
        self.lvl()["searched"] = []
        self.fail_targets.clear()
        g.count("s", 10)
        self.handle_need()
        return "idle_search"

    def run(self) -> None:
        g = self.g
        start_t = self.turn()
        start_actions = 0
        counts: dict[str, int] = {}
        last_t = -1
        same = 0
        last_prog: tuple[str, int, int] = ("", 0, 0)
        prog_t = start_t
        stalls = 0
        while True:
            if g.closed or g.need is None:
                break
            t = self.turn()
            if t >= TURN_CAP - 20:
                self.ev("TURN CAP reached")
                break
            if t - start_t >= TURN_BUDGET:
                break
            if start_actions > 4000:
                break
            known = sum(1 for row in g.obs.rows() for ch in row if ch != " ")
            prog = (str(g.obs.stats.level), known // 5, self.kills)
            if prog != last_prog:
                last_prog = prog
                prog_t = t
            elif t - prog_t > 250:
                if stalls >= 2:
                    self.ev("STALL: no progress for 250 turns; stopping run")
                    break
                stalls += 1
                self.ev("STALL: resetting search memory, unblocking Mines")
                lv = self.lvl()
                lv["searched"] = []
                if lv.get("blocked_down"):
                    lv["mines_ok"] = True
                    lv["down"] = lv["blocked_down"][0]
                    lv["blocked_down"] = []
                self.fail_targets.clear()
                self.stuck_boulders.clear()
                self.search_fail.clear()
                prog_t = t
            what = self.step()
            start_actions += 1
            counts[what] = counts.get(what, 0) + 1
            if what == "closed":
                break
            nt = self.turn()
            if nt == last_t:
                same += 1
                if same > 25:
                    self.ev("stuck; random walk/search")
                    g.keys("ms")
                    self.handle_need()
                    self.fail_targets.clear()
                    same = 0
            else:
                same = 0
            last_t = nt
            if what in ("descend",):
                self.save()
        print("steps:", counts)
        self.save()


def main(game: Game) -> None:
    bot = Bot(game)
    try:
        bot.run()
    except GameOver as e:
        print("GAME OVER", e)
        bot.save()
    if not game.closed:
        print(game.screen())
        s = game.obs.stats
        print("T", s.time, "depth", s.depth, "hp", s.hp, s.hp_max, "xl", s.xl,
              "hunger", s.hunger)
    else:
        print("ENDING", game.ending)
    print("recent:", " | ".join(m.text for m in game.log.last(12)))
