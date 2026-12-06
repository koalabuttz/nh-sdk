"""scop1: autonomous diver.  Creates the character if needed, then explores,
fights, eats/prays, and descends (preferring the Gnomish Mines).

Run: nhsdk run scop1 bots/scop1/bot.py
"""

from __future__ import annotations

import json
import os
import time
from collections import deque
from pathlib import Path
from typing import Any

from nhsdk import (AckNeed, Fact, Game, GameOver, KeyNeed, LineNeed, MenuNeed,
                   PositionNeed, YnNeed, here, look)

STATE = Path(__file__).with_name("state.json")
TURN_CAP = 4990
WALL_LIMIT = float(os.environ.get("SCOP_WALL", "520"))
STEP_LIMIT = int(os.environ.get("SCOP_STEPS", "20000"))

DIRS: dict[tuple[int, int], str] = {
    (-1, 0): "h", (1, 0): "l", (0, -1): "k", (0, 1): "j",
    (-1, -1): "y", (1, -1): "u", (-1, 1): "b", (1, 1): "n",
}
EDIBLE = {"newt", "jackal", "sewer rat", "grid bug", "gnome", "gnome lord",
          "gnome king", "dwarf", "hobbit", "giant rat", "coyote", "fox",
          "gecko", "iguana", "rothe", "hill orc", "Mordor orc", "Uruk-hai",
          "goblin", "hobgoblin", "lichen", "baby crocodile", "giant ant",
          "fire ant", "jaguar", "lynx", "dingo", "garter snake", "acid blob",
          "dwarf lord", "dwarf king", "orc", "monkey", "ape", "wolf",
          "baby gray dragon", "gnoll", "rabid rat", "crocodile", "bugbear",
          "manes", "imp", "large dog", "water moccasin"}
EDIBLE -= {"large dog", "water moccasin"}
EDIBLE |= {"rock mole", "woodchuck", "leocrotta", "owlbear", "yeti", "mumak",
           "wolf", "warg", "winter wolf cub", "hill giant", "stone giant",
           "giant beetle" if False else "gnome lord", "brown mold", "red mold",
           "green mold", "violet fungus", "shrieker", "gray ooze", "brown pudding",
           "giant eel", "piranha", "lizard", "Woodland-elf", "Green-elf",
           "Grey-elf", "elf", "hobbit", "dwarf", "bugbear", "Uruk-hai",
           "Mordor orc", "orc shaman", "snow orc", "floating eye", "ape",
           "carnivorous ape", "titanothere", "baluchitherium", "wumpus",
           "kitten" if False else "jackalwere" if False else "sewer rat",
           "giant", "ettin", "minotaur", "quivering blob", "gelatinous cube",
           "large cat" if False else "lynx", "panther", "tiger", "warhorse" if False else "ogre",
           "ogre lord", "ogre king", "dingo", "coyote", "rothe", "spotted jelly" if False else "rabid rat"}
FOODS = ("food ration", "cram ration", "lembas wafer", "K-ration", "C-ration",
         "apple", "orange", "pear", "melon", "banana", "carrot", "kelp frond",
         "slime mold", "fortune cookie", "cream pie", "candy bar", "pancake",
         "meatball", "meat stick", "huge chunk of meat", "royal jelly",
         "eucalyptus leaf", "clove of garlic", "sprig of wolfsbane")
ARMOR = {"iron shoes": "boots", "hard shoes": "boots", "low boots": "boots",
         "walking shoes": "boots", "high boots": "boots", "jackboots": "boots",
         "dwarvish iron helm": "helm", "hard hat": "helm", "orcish helm": "helm",
         "iron skull cap": "helm", "elven leather helm": "helm", "leather hat": "helm",
         "dwarvish mithril-coat": "body", "elven mithril-coat": "body",
         "orcish chain mail": "body", "crude chain mail": "body",
         "orcish ring mail": "body", "crude ring mail": "body", "ring mail": "body",
         "studded leather armor": "body", "leather armor": "body",
         "scale mail": "body", "chain mail": "body", "splint mail": "body",
         "banded mail": "body", "bronze plate mail": "body", "plate mail": "body"}


def armor_slot(text: str) -> str | None:
    best = None
    for k, v in ARMOR.items():
        if k in text and (best is None or len(k) > len(best[0])):
            best = (k, v)
    return best[1] if best else None


NOT_FOOD = ("potion", "gem", "stone", "glass", "ring", "wand", "spellbook",
            "amulet", "for sale", "unpaid", "zorkmid", "corpse", "scroll")


def is_food(text: str) -> bool:
    return any(f in text for f in FOODS) and not any(w in text for w in NOT_FOOD)


SLOW = ("mimic", "floating eye", "zombie", "mummy", "gelatinous cube", "lichen",
        "mold", "acid blob", "jelly", "ooze", "pudding", "violet fungus",
        "shrieker", "dwarf", "gnome", "kobold", "giant beetle", "quivering blob",
        "piercer", "hill orc", "Mordor orc", "rothe", "bugbear", "hobbit",
        "crocodile", "ogre", "homunculus" if False else "lizard", "newt",
        "rat" if False else "giant turtle", "worm", "large kobold")
MON = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ@&;:'~")
OBJ = set(")[%?!/=*(\"$`0")
FLOOR = set(".<>_{\\")

Pos = tuple[int, int]


def log(*a: Any) -> None:
    print(*a, flush=True)


class Bot:
    def __init__(self, game: Game) -> None:
        self.g = game
        self.t0 = time.time()
        st: dict[str, Any] = {}
        if STATE.exists():
            st = json.loads(STATE.read_text())
        if st.get("character") != game.character:
            st = {"character": game.character, "levels": {}, "in_mines": False,
                  "last_pray": None, "soko": False, "events": [],
                  "max_depth": 0, "level_turn0": {}}
        self.st = st
        self.steps = 0
        self.peaceful: dict[Pos, int] = {}
        self.stuck_goal: Pos | None = None
        self.stuck_n = 0
        self.last_pos: Pos | None = None
        self.locked: set[Pos] = set()
        self.trapinfo: dict[Pos, str] = {}
        self.trapdesc: dict[Pos, str] = {}
        self.elbereth_at: Pos | None = None
        self.prev_hp = 0
        self.trace: deque[str] = deque(maxlen=40)
        self.hostile_seen: dict[Pos, tuple[int, str]] = {}
        self.e_hp = 0
        self.e_fails = 0
        self.names: dict[Pos, str] = {}
        self.soko_try: tuple[str, Pos] | None = None
        self.pressed_down = False
        self.e_fail_t = -100
        self.avoid: set[Pos] = set()
        self.kill: tuple[str, Pos, int] | None = None
        self.ghist: deque[tuple[Pos, Pos]] = deque(maxlen=24)
        self.e_t = 0
        self.last_down: tuple[str, Pos] | None = None

    # ------------------------------------------------------------ state
    def save(self) -> None:
        STATE.write_text(json.dumps(self.st))

    def event(self, s: str) -> None:
        o = self.g.obs.stats
        line = "T%s D%s XL%s HP%s/%s %s" % (o.time, o.depth, o.xl, o.hp,
                                            o.hp_max, s)
        log("EV", line)
        self.st["events"].append(line)
        self.st["events"] = self.st["events"][-200:]

    def lkey(self) -> str:
        d = self.g.obs.stats.depth
        return "%s%s" % ("M" if self.st["in_mines"] else "D", d)

    def lev(self) -> dict[str, Any]:
        k = self.lkey()
        L = self.st["levels"]
        if k not in L:
            L[k] = {"explored": [], "doors": [], "searched": {}, "bad": [],
                    "down": [], "up": [], "t0": self.g.obs.stats.time,
                    "arrive": list(self.g.obs.hero or (0, 0))}
        return L[k]  # type: ignore[no-any-return]

    # ------------------------------------------------------------ prompts
    def handle(self, target: Pos | None = None) -> None:
        """Answer whatever is open until the command prompt."""
        g = self.g
        for _ in range(60):
            need = g.need
            if need is None:
                return
            if isinstance(need, KeyNeed):
                if need.kind == "command":
                    return
                g.cancel()
                continue
            if isinstance(need, AckNeed):
                g.ack()
                continue
            if isinstance(need, MenuNeed):
                if need.mode == "none":
                    g.select([])
                else:
                    g.cancel()
                continue
            if isinstance(need, LineNeed):
                g.cancel()
                continue
            if isinstance(need, PositionNeed):
                g.cancel()
                continue
            if isinstance(need, YnNeed):
                p = need.prompt
                if "Really attack" in p:
                    if target is not None:
                        self.peaceful[target] = g.obs.stats.time or 0
                    g.press("n")
                elif "trap door" in p or "hole" in p:
                    g.press("y")
                elif "Are you sure you want to pray" in p:
                    g.press("y")
                elif ("possessions identified" in p or "Do you want to see" in p
                      or "Do you want" in p and "?" in p and "[ynq]" in p):
                    g.press("n")
                elif need.choices and "n" in need.choices:
                    g.press("n")
                else:
                    g.cancel()
                continue

    # ------------------------------------------------------------ map
    def grid(self) -> list[str]:
        return self.g.obs.rows()

    def is_door(self, x: int, y: int, rows: list[str], doors: set[Pos]) -> bool:
        if (x, y) in doors:
            return True
        c = self.g.obs.cell(x, y)
        return c.char in "|-+" and c.color == "brown"

    def walkable(self, x: int, y: int) -> bool:
        c = self.g.obs.cell(x, y)
        ch = c.char
        if ch == " ":
            return False
        if ch in FLOOR:
            return True
        if ch == "#":
            return c.color not in ("green", "cyan")
        if ch in "|-":
            return c.color == "brown"
        if ch == "+":
            return True
        if ch == "^":
            return (self.trapinfo.get((x, y), "") in ("trap door", "hole")
                    or (bool(self.lev().get("trap_ok"))
                        and "telep" not in self.trapdesc.get((x, y), "telep")
                        and "portal" not in self.trapdesc.get((x, y), "")))
        if ch in "}":
            return False
        if ch in OBJ:
            return True
        if ch in MON:
            f = self.g.obs.fact(x, y)
            if f & Fact.STATUE:
                return False
            if ch == "e":
                return False
            return True
        return False

    def update_memory(self) -> None:
        o = self.g.obs
        L = self.lev()
        h = o.hero
        if h is None:
            return
        if [h[0], h[1]] not in L["explored"]:
            L["explored"].append([h[0], h[1]])
        doors = set(map(tuple, L["doors"]))
        down = set(map(tuple, L["down"]))
        rows = o.rows()
        for y in range(21):
            row = rows[y]
            for x in range(80):
                ch = row[x]
                if ch in "|-+":
                    c = o.cell(x, y)
                    if c.color == "brown":
                        doors.add((x, y))
                elif ch == "<":
                    if [x, y] not in L.setdefault("up", []):
                        L["up"].append([x, y])
                elif ch == ">":
                    if (x, y) not in down:
                        self.event("saw > at %s color %s" % ((x, y), o.cell(x, y).color))
                    down.add((x, y))
        L["doors"] = [list(p) for p in doors]
        L["down"] = [list(p) for p in down]

    def neighbors(self, p: Pos, doors: set[Pos]) -> list[Pos]:
        out = []
        x, y = p
        for (dx, dy) in DIRS:
            nx, ny = x + dx, y + dy
            if not (0 <= nx < 80 and 1 <= ny < 21):
                continue
            if dx != 0 and dy != 0:
                if p in doors or (nx, ny) in doors:
                    continue
            out.append((nx, ny))
        return out

    def bfs(self, blocked: set[Pos], allow_e: bool = False) -> tuple[dict[Pos, Pos | None], dict[Pos, int]]:
        o = self.g.obs
        h = o.hero
        assert h is not None
        L = self.lev()
        doors: set[Pos] = set((int(a[0]), int(a[1])) for a in L["doors"])
        blocked = set(blocked) | set((int(a[0]), int(a[1])) for a in L["bad"])
        blocked |= set((int(a[0]), int(a[1])) for a in L.get("noenter", []))
        prev: dict[Pos, Pos | None] = {h: None}
        dist: dict[Pos, int] = {h: 0}
        q: deque[Pos] = deque([h])
        while q:
            p = q.popleft()
            for n in self.neighbors(p, doors):
                if n in prev or n in blocked:
                    continue
                if not self.walkable(*n) and not (allow_e and o.cell(*n).char == "e"):
                    continue
                prev[n] = p
                dist[n] = dist[p] + 1
                q.append(n)
        return prev, dist

    def first_step(self, prev: dict[Pos, Pos | None], goal: Pos) -> Pos:
        p = goal
        while True:
            q = prev[p]
            if q is None or prev[q] is None:
                return p
            p = q

    # ------------------------------------------------------------ actions
    def step_to(self, n: Pos) -> None:
        g = self.g
        h = g.obs.hero
        assert h is not None
        d = DIRS[(n[0] - h[0], n[1] - h[1])]
        g.press(d)
        self.handle(target=n)

    def attack(self, n: Pos) -> None:
        g = self.g
        h = g.obs.hero
        assert h is not None
        d = DIRS[(n[0] - h[0], n[1] - h[1])]
        cur = g.log.cursor
        g.press("F")
        if g.at_command:
            g.press(d)
        self.handle(target=n)
        import re
        for m in g.log.since(cur):
            mm = re.match(r"You (?:kill|destroy) (?:the |an? )?(.+?)!", m.text)
            if mm:
                self.kill = (mm.group(1), n, g.obs.stats.time or 0)
                if any(w in mm.group(1) for w in ("dwarf", "orc", "Uruk", "hobbit", "soldier", "watchman")):
                    self.lev().setdefault("loot", []).append([n[0], n[1]])
                self.event("killed %s" % mm.group(1))

    def hostile_adjacent(self) -> list[Pos]:
        o = self.g.obs
        h = o.hero
        if h is None:
            return []
        t = o.stats.time or 0
        out = []
        for (dx, dy) in DIRS:
            x, y = h[0] + dx, h[1] + dy
            if not (0 <= x < 80 and 0 <= y < 21):
                continue
            c = o.cell(x, y)
            if c.char not in MON:
                continue
            f = o.fact(x, y)
            if f & (Fact.PET | Fact.STATUE | Fact.HERO):
                continue
            if c.char == "e":
                continue
            if self.peaceful.get((x, y), -99) >= t - 1:
                continue
            out.append((x, y))
        return out

    def visible_hostiles(self) -> list[Pos]:
        o = self.g.obs
        h = o.hero
        if h is None:
            return []
        t = o.stats.time or 0
        out = []
        for y in range(1, 21):
            for x in range(80):
                c = o.cell(x, y)
                if c.char not in MON or c.char in "eI":
                    continue
                f = o.fact(x, y)
                if f & (Fact.PET | Fact.STATUE | Fact.HERO):
                    continue
                if max(abs(x - h[0]), abs(y - h[1])) > 9:
                    continue
                key = (x, y)
                if self.peaceful.get(key, -99) >= t - 1:
                    continue
                hs = self.hostile_seen.get(key)
                if hs is not None and hs[1] == c.char and t - hs[0] <= 3:
                    out.append(key)
                    continue
                if self.is_peaceful(key):
                    continue
                self.hostile_seen[key] = (t, c.char)
                out.append(key)
        return out

    def is_peaceful(self, p: Pos) -> bool:
        r = look(self.g, p[0], p[1])
        self.handle()
        txt = r.text
        self.names[p] = txt
        if "peaceful" in txt or "tame" in txt:
            self.peaceful[p] = self.g.obs.stats.time or 0
            return True
        if "remembered" in txt or "unseen" in txt:
            return False
        return False

    def can_pray(self, emergency: bool = False) -> bool:
        t = self.g.obs.stats.time or 0
        lp = self.st["last_pray"]
        if lp is None:
            return t >= (110 if emergency else 300)
        return bool(t - lp >= (500 if emergency else 1000))

    def pray(self, why: str) -> None:
        g = self.g
        self.event("PRAY " + why)
        c = g.log.cursor
        g.press("#")
        if isinstance(g.need, LineNeed):
            g.type("pray")
        self.handle()
        self.st["last_pray"] = g.obs.stats.time
        msgs = [m.text for m in g.log.since(c)]
        self.event("pray result: " + " | ".join(msgs)[:300])

    def engrave(self) -> None:
        g = self.g
        self.event("ELBERETH")
        g.press("E")
        for _ in range(10):
            need = g.need
            if isinstance(need, YnNeed):
                p = need.prompt
                if "write with" in p:
                    g.press("-")
                elif "add to the current" in p:
                    g.press("n")
                elif "erase" in p.lower() or "wipe" in p.lower():
                    g.press("y")
                else:
                    g.press("n")
            elif isinstance(need, AckNeed):
                g.ack()
            elif isinstance(need, LineNeed):
                g.type("Elbereth")
            else:
                break
        self.handle()
        txt = here(g).text
        self.handle()
        if '"Elbereth"' in txt:
            self.elbereth_at = g.obs.hero
        else:
            self.event("Elbereth check failed: %s" % txt[:80].replace("\n", " / "))
            self.elbereth_at = None
            self.e_fails += 1
            if self.e_fails >= 2:
                self.e_fail_t = g.obs.stats.time or 0
                self.e_fails = 0
        self.e_t = g.obs.stats.time or 0

    def eat(self) -> bool:
        g = self.g
        g.press("e")
        for _ in range(5):
            need = g.need
            if isinstance(need, YnNeed):
                if "eat it?" in need.prompt or "eat one?" in need.prompt:
                    g.press("n")
                    continue
                letters = need.letters
                if letters:
                    g.press(letters[0])
                    self.handle()
                    self.event("ate " + letters[0])
                    return True
                g.cancel()
                break
            else:
                break
        self.handle()
        return False

    def eye_adjacent(self) -> Pos | None:
        o = self.g.obs
        h = o.hero
        if h is None:
            return None
        for (dx, dy) in DIRS:
            x, y = h[0] + dx, h[1] + dy
            if 0 <= x < 80 and 0 <= y < 21:
                c = o.cell(x, y)
                if c.char == "e" and not (o.fact(x, y) & (Fact.PET | Fact.STATUE)):
                    return (x, y)
        return None

    def inventory(self) -> list[tuple[str, str]]:
        g = self.g
        import re
        g.press("i")
        out: list[tuple[str, str]] = []
        for _ in range(6):
            need = g.need
            if isinstance(need, (MenuNeed, AckNeed)):
                for line in g.text().splitlines():
                    mm = re.match(r"^([a-zA-Z$]) - (.*)$", line.strip())
                    if mm:
                        out.append((mm.group(1), mm.group(2)))
                if isinstance(need, MenuNeed):
                    g.select([])
                else:
                    g.ack()
            else:
                break
        self.handle()
        return out

    def drop_unpaid(self) -> None:
        g = self.g
        for letter, text in self.inventory():
            if "unpaid" in text:
                g.press("d")
                need = g.need
                if isinstance(need, YnNeed) and need.letters is not None and letter in need.letters:
                    g.press(letter)
                    if isinstance(g.need, YnNeed) and g.need.numeric:
                        g.cancel()
                else:
                    g.cancel()
                self.handle()
                self.event("dropped unpaid %s %s" % (letter, text))

    def find_pick(self) -> None:
        for letter, text in self.inventory():
            if "pick-axe" in text or "mattock" in text:
                self.st["pick"] = letter
                self.st["mattock"] = "mattock" in text
                self.event("HAVE DIGGER %s: %s" % (letter, text))
                return

    def wanted(self, text: str) -> bool:
        if "for sale" in text or "zorkmid" in text or "corpse" in text:
            return False
        if not self.st.get("pick") and ("pick-axe" in text or "mattock" in text):
            return True
        sl = armor_slot(text)
        if sl is not None and not self.st.setdefault("worn", {}).get(sl):
            return True
        return False

    def loot_here(self) -> None:
        """Pick up a digging tool or wearable armour (nothing else) here."""
        g = self.g
        txt = here(g).text
        self.handle()
        if not any(self.wanted(line) for line in txt.splitlines()):
            self.event("loot: nothing (%s)" % txt[:80].replace("\n", " / "))
            return
        cur = g.log.cursor
        g.press(",")
        for _ in range(6):
            need = g.need
            if isinstance(need, MenuNeed):
                rows = [r for r in g.menu_rows() if r.selectable and self.wanted(r.text)]
                g.select(rows)
            elif isinstance(need, YnNeed):
                g.press("y" if self.wanted(need.prompt) else "n")
            else:
                break
        self.handle()
        import re
        got = []
        for m in g.log.since(cur):
            mm = re.match(r"^([a-zA-Z]) - (.*)\.$", m.text)
            if mm:
                got.append((mm.group(1), mm.group(2)))
        self.event("loot: %s" % got)
        for letter, text in got:
            if "unpaid" in text:
                self.drop_unpaid()
                continue
            if "pick-axe" in text or "mattock" in text:
                self.st["pick"] = letter
                self.st["mattock"] = "mattock" in text
                self.event("HAVE DIGGER %s: %s" % (letter, text))
            sl = armor_slot(text)
            if sl is not None and not self.st.setdefault("worn", {}).get(sl):
                self.wear(letter, sl, text)

    def wear(self, letter: str, slot: str, text: str) -> None:
        g = self.g
        cur = g.log.cursor
        g.press("W")
        need = g.need
        if isinstance(need, YnNeed) and need.letters is not None and letter in need.letters:
            g.press(letter)
        else:
            g.cancel()
        self.handle()
        msgs = [m.text for m in g.log.since(cur)]
        self.event("wear %s (%s): %s AC now %s" % (text, slot, msgs[:2], g.obs.stats.ac))
        self.st["worn"][slot] = text

    def near_shk(self, p: Pos) -> bool:
        o = self.g.obs
        cache = self.lev().setdefault("shk", {})
        for q in o.find("@"):
            if q == o.hero:
                continue
            k = "%d,%d" % q
            if k not in cache:
                r = look(self.g, q[0], q[1])
                self.handle()
                cache[k] = "shopkeeper" in r.text
            if cache[k] and max(abs(p[0] - q[0]), abs(p[1] - q[1])) <= 10:
                return True
        return False

    def dig_spot_ok(self) -> bool:
        o = self.g.obs
        h = o.hero
        if h is None:
            return False
        for p in o.find("@"):
            if p == h:
                continue
            k = "%d,%d" % p
            cache = self.lev().setdefault("shk", {})
            if k not in cache:
                r = look(self.g, p[0], p[1])
                self.handle()
                cache[k] = "shopkeeper" in r.text
            if cache[k] and max(abs(p[0] - h[0]), abs(p[1] - h[1])) <= 12:
                return False
        return True

    def dig_down(self) -> str:
        g = self.g
        pick = self.st.get("pick")
        if not pick:
            return "nopick"
        if self.st.get("mattock") and not self.st.get("shield_off"):
            g.press("T")
            need = g.need
            if isinstance(need, YnNeed) and need.letters and "c" in need.letters:
                g.press("c")
            elif isinstance(need, YnNeed):
                g.cancel()
            self.handle()
            self.st["shield_off"] = True
            self.event("took off shield for mattock")
            return "shield"
        cur = g.log.cursor
        d0 = g.obs.stats.depth
        g.press("a")
        need = g.need
        if isinstance(need, YnNeed) and need.letters is not None:
            if pick not in need.letters:
                g.cancel()
                self.handle()
                self.st["pick"] = None
                self.find_pick()
                return "lost"
            g.press(pick)
        for _ in range(8):
            need = g.need
            if isinstance(need, KeyNeed) and need.kind == "direction":
                g.press(">")
            elif isinstance(need, YnNeed) and "dig" in need.prompt.lower():
                g.press(">")
            elif isinstance(need, YnNeed):
                g.press("y" if "ontinue" in need.prompt else "n")
            elif isinstance(need, AckNeed):
                g.ack()
            else:
                break
        self.handle()
        txt = " | ".join(m.text for m in g.log.since(cur))
        if g.obs.stats.depth != d0:
            return "fell"
        if "too hard to dig" in txt or "can't dig" in txt or "cannot dig" in txt \
                or "here is too hard" in txt or "stairs are too hard" in txt \
                or "not enough room" in txt or "throne" in txt or "altar" in txt:
            self.event("dig refused: %s" % txt[:120])
            return "refused"
        return "dug"

    def oracle_logic(self, h: Pos, L: dict[str, Any], hostiles: list[Pos]) -> bool:
        g = self.g
        o = g.obs
        if self.st.get("oracle") or self.st["in_mines"]:
            return False
        gold = o.stats.gold or 0
        # pick up gold lying near
        if gold < 60 and not hostiles:
            if L.get("gold_here") == [h[0], h[1]]:
                L["gold_here"] = None
                cur = g.log.cursor
                g.press(",")
                need = g.need
                if isinstance(need, MenuNeed):
                    rows = [r for r in g.menu_rows() if r.selectable and "gold piece" in r.text]
                    g.select(rows)
                elif isinstance(need, YnNeed):
                    g.cancel()
                self.handle()
                self.event("gold pickup: %s ($%s)" % ([m.text for m in g.log.since(cur)][:2], g.obs.stats.gold))
                return True
            pg, dg = self.bfs(set())
            golds = [p for p in o.find("$") if p in dg and dg[p] <= 10
                     and [p[0], p[1]] not in L.setdefault("gold_bad", [])]
            if golds:
                tgt = min(golds, key=lambda p: dg[p])
                if dg[tgt] == 1:
                    L["gold_here"] = [tgt[0], tgt[1]]
                    L["gold_bad"].append([tgt[0], tgt[1]])
                self.go(pg, tgt)
                return True
        if gold < 50:
            return False
        orc = L.setdefault("oracle_at", None)
        if orc is None:
            for p in o.find("@"):
                if p == h:
                    continue
                k = "%d,%d" % p
                cache = L.setdefault("at_seen", {})
                if k not in cache:
                    r = look(g, p[0], p[1])
                    self.handle()
                    cache[k] = "Oracle" in r.text
                if cache[k]:
                    L["oracle_at"] = [p[0], p[1]]
                    self.event("ORACLE seen at %s" % (p,))
                    orc = L["oracle_at"]
                    break
        if orc is None:
            return False
        op: Pos = (orc[0], orc[1])
        if max(abs(op[0] - h[0]), abs(op[1] - h[1])) == 1:
            cur = g.log.cursor
            g.press("#")
            if isinstance(g.need, LineNeed):
                g.type("chat")
            if isinstance(g.need, KeyNeed) and g.need.kind == "direction":
                g.press(DIRS[(op[0] - h[0], op[1] - h[1])])
            for _ in range(10):
                need = g.need
                if isinstance(need, YnNeed) and "minor consultation" in need.prompt:
                    g.press("y")
                elif isinstance(need, YnNeed):
                    g.press("n")
                elif isinstance(need, AckNeed):
                    g.ack()
                elif isinstance(need, MenuNeed):
                    g.select([])
                else:
                    break
            self.handle()
            txt = " | ".join(m.text for m in g.log.since(cur))
            self.event("ORACLE chat: %s ($%s)" % (txt[:200], g.obs.stats.gold))
            if (g.obs.stats.gold or 0) < gold:
                self.st["oracle"] = True
                self.event("ORACLE CONSULTED")
            else:
                L["oracle_tries"] = L.get("oracle_tries", 0) + 1
                if L["oracle_tries"] > 3:
                    self.st["oracle"] = True
            return True
        po, do = self.bfs(set())
        adjs = [q for q in do if max(abs(q[0] - op[0]), abs(q[1] - op[1])) == 1]
        if adjs:
            self.go(po, min(adjs, key=lambda q: do[q]))
            return True
        return False

    def try_corpse(self) -> bool:
        k = self.kill
        g = self.g
        o = g.obs
        if k is None:
            return False
        name, pos, t0 = k
        t = o.stats.time or 0
        if (name not in EDIBLE or t - t0 > 30 or o.stats.hunger == "Satiated"
                or self.lev().get("ate_at") == [pos[0], pos[1], t0]):
            return False
        h = o.hero
        if h is None:
            return False
        if h != pos:
            prev, dist = self.bfs(set())
            if pos not in dist or dist[pos] > 4:
                return False
            self.go(prev, pos)
            return True
        tries = self.lev().get("eat_tries", {})
        key = "%d,%d,%d" % (pos[0], pos[1], t0)
        tries[key] = tries.get(key, 0) + 1
        self.lev()["eat_tries"] = tries
        if tries[key] >= 4:
            self.lev()["ate_at"] = [pos[0], pos[1], t0]
        g.press("e")
        need = g.need
        if isinstance(need, YnNeed) and "corpse here; eat it?" in need.prompt and name in need.prompt:
            cur = g.log.cursor
            g.press("y")
            self.handle()
            txt = [m.text for m in g.log.since(cur)]
            if any("finish eating" in x for x in txt):
                self.lev()["ate_at"] = [pos[0], pos[1], t0]
            self.event("ate %s corpse: %s" % (name, txt[:3]))
            return True
        self.lev()["ate_at"] = [pos[0], pos[1], t0]
        g.cancel()
        self.handle()
        return False

    def food_target(self) -> Pos | None:
        o = self.g.obs
        L = self.lev()
        seen = L.setdefault("food_seen", {})
        h = o.hero
        if h is None:
            return None
        if seen.get("%d,%d" % h):
            return h
        best: Pos | None = None
        bd = 99
        for p in o.find("%"):
            k = "%d,%d" % p
            if k not in seen:
                if max(abs(p[0] - h[0]), abs(p[1] - h[1])) > 12:
                    continue
                r = look(self.g, p[0], p[1])
                self.handle()
                txt = r.text
                seen[k] = is_food(txt) and not self.near_shk(p)
                if seen[k]:
                    self.event("food spotted at %s: %s" % (p, txt[:60]))
            if seen[k]:
                d = max(abs(p[0] - h[0]), abs(p[1] - h[1]))
                if d < bd:
                    best, bd = p, d
        return best

    def rest(self, n: int = 20) -> None:
        g = self.g
        g.count("s", n)
        self.handle()
        if g.last is not None and g.last.took_time is False:
            # refused (a monster next to us): force one search
            g.keys("ms")
            self.handle()

    def throw_at(self, p: Pos) -> bool:
        g = self.g
        h = g.obs.hero
        assert h is not None
        g.press("t")
        need = g.need
        if isinstance(need, YnNeed) and need.letters is not None and "b" in need.letters:
            g.press("b")
            if isinstance(g.need, KeyNeed) and g.need.kind == "direction":
                g.press(DIRS[(p[0] - h[0], p[1] - h[1])])
            self.handle()
            self.event("threw dagger at %s" % (p,))
            return True
        g.cancel()
        self.handle()
        return False

    # ------------------------------------------------------------ goals
    def trap_scan(self) -> None:
        o = self.g.obs
        for p in o.find("^"):
            if p not in self.trapinfo:
                r = look(self.g, p[0], p[1])
                self.handle()
                txt = r.text
                kind = "trap door" if "trap door" in txt else (
                    "hole" if "hole" in txt else "other")
                self.trapinfo[p] = kind
                self.trapdesc[p] = txt
                if kind != "other":
                    self.event("found %s at %s" % (kind, p))

    def dig_logic(self, h: Pos, L: dict[str, Any]) -> bool:
        g = self.g
        o = g.obs
        # loot dwarves for a digging tool
        if L.get("loot"):
            tgt = (L["loot"][0][0], L["loot"][0][1])
            if h == tgt:
                L["loot"].pop(0)
                self.loot_here()
                return True
            pl, dl = self.bfs(set())
            if tgt in dl and dl[tgt] <= 20:
                self.go(pl, tgt)
                return True
            L["loot"].pop(0)
        # spot digging tools / armour lying around
        if True:
            seen = L.setdefault("tool_seen", {})
            for p in o.find("(") + o.find("["):
                k = "%d,%d" % p
                if k not in seen:
                    if max(abs(p[0] - h[0]), abs(p[1] - h[1])) > 15:
                        continue
                    r = look(g, p[0], p[1])
                    self.handle()
                    import re
                    mm = re.search(r"\(([^()]*)\)\s*$", r.text.strip())
                    name = mm.group(1) if mm else ""
                    seen[k] = self.wanted(name) and "," not in name and not self.near_shk(p)
                    if seen[k]:
                        self.event("item spotted at %s: %s" % (p, r.text[:60]))
                if seen[k]:
                    L.setdefault("loot", []).append([p[0], p[1]])
                    seen[k] = False
                    return False
        if not self.st.get("pick"):
            return False
        # we have a digger
        if self.st["in_mines"]:
            # climb back to the main dungeon: the Dungeons of Doom go deeper
            ups = [(q[0], q[1]) for q in L.get("up", [])]
            arr = L.get("arrive")
            if arr and [arr[0], arr[1]] in L.get("up", []):
                ups = [(arr[0], arr[1])] + ups
            if h in ups:
                self.event("climbing out of the Mines")
                g.press("<")
                self.handle()
                return True
            pu, du = self.bfs(set())
            ru = [q for q in ups if q in du]
            if ru:
                self.go(pu, ru[0])
                return True
            return False  # explore to find '<'
        return False

    def dig_mode(self, h: Pos, L: dict[str, Any]) -> bool:
        """Dig down where we stand (Elbereth first). True if an action was taken."""
        g = self.g
        o = g.obs
        if not self.st.get("pick") or self.st["in_mines"]:
            return False
        if (o.stats.depth or 0) < 2:
            return False
        if L.get("dig_refused", 0) >= 6:
            return False  # undiggable level: use stairs
        if L.get("dig_move"):
            L["dig_move"] -= 1
            return False
        if not self.dig_spot_ok():
            return False
        t = o.stats.time or 0
        hp, hpm = o.stats.hp or 0, o.stats.hp_max or 1
        adj = [p for p in self.hostile_adjacent() if not self.is_peaceful(p)]
        dn = L.get("dig_n", 0) if L.get("dig_pos") == [h[0], h[1]] else 0
        if adj and not (hp < hpm * 0.3 and dn >= 6):
            return False  # fight first (normal combat code)
        if not adj and hp < hpm * 0.7 and t < 4500 and L.get("dig_rest", 0) < 60:
            if (self.elbereth_at != h and t - self.e_fail_t > 30
                    and o.cell(*h).char not in "<>" and L.get("e_tries", 0) < 6):
                L["e_tries"] = L.get("e_tries", 0) + 1
                self.engrave()
                return True
            L["dig_rest"] = L.get("dig_rest", 0) + 1
            self.rest(10)
            return True
        L["dig_pos"] = [h[0], h[1]]
        L["dig_n"] = dn + 1
        if (self.elbereth_at != h and t - self.e_fail_t > 30
                and o.cell(*h).char not in "<>" and L.get("e_tries", 0) < 4):
            L["e_tries"] = L.get("e_tries", 0) + 1
            self.engrave()
            return True
        self.last_down = None
        dr = self.dig_down()
        if dr == "refused" and h in [(q[0], q[1]) for q in L["down"] + L.get("up", [])] or (
                dr == "refused" and o.cell(*h).char in "<>"):
            for (dx, dy), key in DIRS.items():
                nx, ny = h[0] + dx, h[1] + dy
                if 0 <= nx < 80 and 1 <= ny < 21 and o.cell(nx, ny).char == ".":
                    g.press(key)
                    self.handle()
                    return True
        if dr == "refused":
            L["dig_refused"] = L.get("dig_refused", 0) + 1
            L["dig_move"] = 3
        return True

    def want_down_now(self) -> bool:
        """Is this level done enough to take a staircase down?"""
        o = self.g.obs
        L = self.lev()
        t = o.stats.time or 0
        spent = t - L["t0"]
        depth = o.stats.depth or 0
        if t > 2500:
            return True
        if self.st["in_mines"]:
            top = self.st.get("mines_top", depth)
            ml = depth - top + 1
            if ml in (3, 4) and not self.st.get("town"):
                if L["doors"]:  # mines filler levels have no doors: this is Minetown
                    return bool(spent > 900)
                return bool(L.get("exhausted")) or spent > 450
            xl = o.stats.xl or 1
            if xl < depth - 1 and t < 3300:
                return bool(L.get("exhausted")) or spent > 500
            return True
        if depth == 1:
            return True
        xl = o.stats.xl or 1
        if xl < depth - 1:
            # under-levelled for the next level: linger (fights come to us)
            return bool(L.get("exhausted")) and spent > 500
        return bool(L.get("exhausted")) or spent > 600

    def down_targets(self) -> list[Pos]:
        """Where to go down, in preference order (may be empty)."""
        o = self.g.obs
        L = self.lev()
        depth = o.stats.depth or 0
        downs: list[Pos] = [(p[0], p[1]) for p in L["down"]
                            if self.st["in_mines"] or p not in L.get("mines_down", [])]
        if self.st.get("pick") and not self.st["in_mines"]:
            pass
        main = [(p[0], p[1]) for p in L.get("main_down", [])]
        traps = [p for p, k in self.trapinfo.items() if k != "other"]
        if not self.want_down_now():
            return []
        if self.st.get("mines_forced") and not self.st["in_mines"]:
            md = [(p[0], p[1]) for p in L.get("mines_down", [])]
            if md:
                return md
        if (not self.st["in_mines"] and 2 <= depth <= 4
                and not self.st.get("mines_skipped")):
            if self.st.get("mines_seen"):
                return downs + traps
            other = [p for p in downs if p not in main]
            if other:
                return other
            return main + traps
        return downs + traps

    def frontier(self, dist: dict[Pos, int]) -> Pos | None:
        o = self.g.obs
        L = self.lev()
        ex = set(map(tuple, L["explored"]))
        bad = set(map(tuple, L["bad"]))
        rows = o.rows()
        best: Pos | None = None
        bd = 10 ** 9
        for p, d in dist.items():
            if p in ex or p in bad or d >= bd:
                continue
            x, y = p
            unk = False
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < 80 and 1 <= ny < 21 and rows[ny][nx] == " ":
                        unk = True
            if unk:
                best, bd = p, d
        return best

    def search_spot(self, dist: dict[Pos, int]) -> Pos | None:
        o = self.g.obs
        L = self.lev()
        rows = o.rows()
        bad = set(map(tuple, L["bad"]))
        cap = L.get("search_cap", 20)
        best: Pos | None = None
        bs = -10 ** 9
        for p, d in dist.items():
            if p in bad:
                continue
            x, y = p
            if rows[y][x] in MON and p != o.hero:
                continue
            nwalk = 0
            nsolid = 0
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if dx == 0 and dy == 0:
                        continue
                    nx, ny = x + dx, y + dy
                    if not (0 <= nx < 80 and 1 <= ny < 21):
                        continue
                    if self.walkable(nx, ny):
                        nwalk += 1
                    else:
                        nsolid += 1
            if nsolid == 0:
                continue
            nunk = 0
            for dx in range(-3, 4):
                for dy in range(-3, 4):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < 80 and 1 <= ny < 21 and rows[ny][nx] == " ":
                        nunk += 1
            if nunk < 4:
                continue
            done = L["searched"].get("%d,%d" % p, 0)
            if done >= cap:
                continue
            dead = nwalk <= 1
            score = nunk + (15 if dead else 0) - d // 4 - done // 2
            if score > bs:
                best, bs = p, score
        if best is None and dist:
            L["search_cap"] = cap + 20
            if cap < 200:
                return self.search_spot(dist)
            L["search_cap"] = 20
            L["searched"] = {}
        return best

    # ------------------------------------------------------------ loop
    def dungeon_name(self) -> str:
        g = self.g
        g.press("^O")
        texts: list[str] = []
        for _ in range(10):
            need = g.need
            if isinstance(need, AckNeed):
                texts.append(g.text())
                g.ack()
            elif isinstance(need, MenuNeed):
                texts.append(g.text())
                g.select([])
            else:
                break
        self.handle()
        cur = "?"
        for line in "\n".join(texts).splitlines():
            if line and not line[0].isspace() and ":" in line:
                cur = line.split(":")[0].strip()
            if "You are here" in line:
                return cur
        return cur

    def chronicle(self) -> str:
        g = self.g
        g.press("#")
        if not isinstance(g.need, LineNeed):
            self.handle()
            return ""
        g.type("chronicle")
        texts: list[str] = []
        for _ in range(10):
            need = g.need
            if isinstance(need, AckNeed):
                texts.append(g.text())
                g.ack()
            elif isinstance(need, MenuNeed):
                texts.append(g.text())
                g.select([])
            else:
                break
        self.handle()
        return "\n".join(texts)

    def check_level_change(self, prev_depth: int | None, prev_yellow: bool) -> None:
        o = self.g.obs
        d = o.stats.depth
        if d is None or prev_depth is None or d == prev_depth:
            return
        dn = self.dungeon_name()
        self.event("dungeon: %s" % dn)
        if self.soko_try is not None and d < prev_depth and "Sokoban" not in dn:
            sk, sp = self.soko_try
            SL = self.st["levels"].get(sk)
            if SL is not None:
                SL.setdefault("not_soko", []).append([sp[0], sp[1]])
            self.soko_try = None
            self.event("that '<' was not Sokoban; back down")
            self.g.press(">")
            self.handle()
            return
        self.soko_try = None
        if "Sokoban" in dn:
            self.st["soko"] = True
            self.event("ENTERED SOKOBAN")
            self.g.press(">")
            self.handle()
            self.trapinfo = {}
            self.trapdesc = {}
            return
        if "Dungeons of Doom" in dn and self.st["in_mines"]:
            self.st["in_mines"] = False
            self.event("BACK IN THE DUNGEONS OF DOOM")
            hh = self.g.obs.hero
            if hh is not None:
                self.lev().setdefault("mines_down", []).append([hh[0], hh[1]])
        if ("Mines" in dn and not self.st["in_mines"] and d > prev_depth
                and (o.stats.xl or 1) < 4 and self.last_down is not None
                and not self.st.get("mines_forced")):
            # too weak for the Mines: go back up, never take that '>' again
            pk, pos = self.last_down
            PL = self.st["levels"].get(pk)
            if PL is not None:
                PL.setdefault("mines_down", []).append([pos[0], pos[1]])
                PL.setdefault("main_down", []).append([pos[0], pos[1]])
            self.st["mines_seen"] = True
            self.event("Mines found but XL<4: back up, main dungeon instead")
            self.g.press("<")
            self.handle()
            self.trapinfo = {}
            self.trapdesc = {}
            return
        if "Mines" in dn and not self.st["in_mines"]:
            self.st["in_mines"] = True
            self.st["mines_top"] = d
            self.event("ENTERED MINES")
        elif ("Dungeons of Doom" in dn and not self.st["in_mines"]
              and d == prev_depth + 1 and 2 <= prev_depth <= 4
              and self.last_down is not None and not self.st.get("mines_skipped")
              and not self.st.get("pick")):
            pk, pos = self.last_down
            PL = self.st["levels"].get(pk)
            if PL is not None:
                PL.setdefault("main_down", []).append([pos[0], pos[1]])
                others = [q for q in PL["down"] if q not in PL["main_down"]]
                if others:
                    self.event("took main '>'; going back up for the other")
                    self.g.press("<")
                    self.handle()
                    self.trapinfo = {}
                    self.trapdesc = {}
                    return
        if d >= 5 and not self.st["in_mines"]:
            self.st["mines_skipped"] = True
        if d > self.st["max_depth"]:
            self.st["max_depth"] = d
        self.trapinfo = {}
        self.trapdesc = {}
        self.peaceful = {}
        self.locked = set()
        self.elbereth_at = None
        pd_flag = self.pressed_down
        self.pressed_down = False
        if d > prev_depth and pd_flag:
            hh = self.g.obs.hero
            LL = self.lev()
            if hh is not None and [hh[0], hh[1]] not in LL.setdefault("up", []):
                LL["up"].append([hh[0], hh[1]])
        self.event("NEW LEVEL %s" % self.lkey())
        self.lev()["t_enter"] = o.stats.time or 0
        self.lev()["stuck_reported"] = False
        self.save()

    def tick(self) -> str | None:
        g = self.g
        self.handle()
        if g.need is None:
            return "closed"
        o = g.obs
        s = o.stats
        t = s.time or 0
        if t >= TURN_CAP:
            return "cap"
        h = o.hero
        if h is None:
            g.press("s")
            self.handle()
            return None
        self.update_memory()
        L = self.lev()
        if t - L.get("bad_t", L["t0"]) > 200:
            L["bad_t"] = t
            if L["bad"]:
                L["bad"] = []
        if (L.get("exhausted") and L["down"] and not L.get("trap_ok")
                and t - L.get("t_enter", L["t0"]) > 900):
            L["trap_ok"] = True
            self.event("traps now walkable on this level")
        if t - L.get("t_enter", L["t0"]) > 1300 and not L.get("stuck_reported"):
            L["stuck_reported"] = True
            return "stuck"
        if (self.st["in_mines"] and not self.st.get("town")
                and self.steps % 40 == 0):
            if "Mine Town" in self.chronicle():
                self.st["town"] = True
                self.event("MINETOWN REACHED")
        hp, hpm = s.hp or 0, s.hp_max or 1

        # emergencies
        if (hp <= 5 or hp * 7 <= hpm) and self.can_pray(emergency=True):
            self.pray("low hp %d/%d" % (hp, hpm))
            return None
        if not self.st.get("lycan") and any("feverish" in m.text for m in g.log.last(20)):
            self.st["lycan"] = True
            self.event("LYCANTHROPY")
        if self.st.get("lycan") and self.can_pray() and not self.hostile_adjacent():
            self.pray("lycanthropy")
            if any("purified" in m.text for m in g.log.last(20)):
                self.st["lycan"] = False
            return None
        if s.hunger in ("Weak", "Fainting", "Fainted") and L.get("no_food_w") != t:
            if self.eat():
                return None
            L["no_food_w"] = t
        if s.hunger in ("Weak", "Fainting", "Fainted"):
            lp = self.st["last_pray"]
            gap = t - lp if lp is not None else 10 ** 6
            need_gap = (1000 if hp < hpm * 0.8 else 700) if s.hunger == "Weak" else 450
            if gap >= need_gap and t >= 300:
                self.pray("hunger " + str(s.hunger))
                return None
        if s.hunger == "Hungry" and not L.get("no_food_t") == t and not self.hostile_adjacent():
            if self.eat():
                return None
            L["no_food_t"] = t

        if self.dig_mode(h, L):
            return None

        adj = self.hostile_adjacent()
        adj = [p for p in adj if not self.is_peaceful(p)]
        hostiles = self.visible_hostiles()
        for p in adj:
            if p not in hostiles:
                hostiles.append(p)
        crowd = len(hostiles) >= 4
        self.avoid = set()
        if crowd:
            for (hx, hy) in hostiles:
                for dx in range(-2, 3):
                    for dy in range(-2, 3):
                        self.avoid.add((hx + dx, hy + dy))
            self.avoid.discard(h)
            if not L.get("crowd_noted"):
                L["crowd_noted"] = True
                self.event("CROWD of %d hostiles" % len(hostiles))
        danger = hp * 2 < hpm or hp < 7
        on_e = self.elbereth_at == h
        if not on_e:
            self.elbereth_at = None
        # resting upstairs after an escape
        if self.st.get("resting_up"):
            if adj:
                self.attack(adj[0])
                return None
            if hp >= hpm * 0.85 or L.get("rest_fail", 0) >= 30:
                self.st["resting_up"] = False
                L["rest_fail"] = 0
                self.event("rested upstairs; going back down")
                g.press(">")
                self.handle()
                return None
            before = hp
            self.rest(15)
            if (g.obs.stats.hp or 0) <= before:
                L["rest_fail"] = L.get("rest_fail", 0) + 1
            return None
        if (danger or (crowd and hp < hpm * 0.7)) and (adj or hostiles):
            # escape up the stairs we came by, if close
            arr = L.get("arrive")
            ups_known = [q for q in L.get("up", []) if q not in L.get("not_soko", []) or True]
            if (s.depth or 0) > 1 and ups_known and not (arr and [arr[0], arr[1]] in ups_known):
                arr = ups_known[0]
            if (s.depth or 0) > 1 and len(ups_known) > 1 and arr:
                pu0, du0 = self.bfs(set())
                rk = [q for q in ups_known if (q[0], q[1]) in du0]
                if rk:
                    arr = min(rk, key=lambda q: du0[(q[0], q[1])])
            if arr and [arr[0], arr[1]] in L.get("up", []) and (s.depth or 0) > 1:
                ap: Pos = (arr[0], arr[1])
                if h == ap:
                    self.event("ESCAPE UP")
                    self.st["resting_up"] = True
                    self.st["escape_from"] = self.lkey()
                    g.press("<")
                    self.handle()
                    return None
                pu, du = self.bfs(set())
                if ap in du and (du[ap] <= 8 or (hp * 5 < hpm * 2 and du[ap] <= 25)
                                 or crowd):
                    self.go(pu, ap)
                    return None
            # slow attackers only: walk away from them
            if adj and all(any(w in self.names.get(p, "") for w in SLOW) for p in adj):
                best = None
                bd = 0
                for (dx, dy), key in DIRS.items():
                    q = (h[0] + dx, h[1] + dy)
                    if not (0 <= q[0] < 80 and 1 <= q[1] < 21) or not self.walkable(*q):
                        continue
                    if o.cell(*q).char in MON:
                        continue
                    dmin = min(max(abs(q[0] - a[0]), abs(q[1] - a[1])) for a in hostiles)
                    if dmin >= 2 and dmin > bd:
                        best, bd = key, dmin
                if best is not None:
                    self.event("retreat from slow %s" % [self.names.get(p, "?")[-20:] for p in adj])
                    g.press(best)
                    self.handle()
                    return None
            melee = [p for p in adj if o.cell(*p).char != "@"]
            if hpm < 30:
                melee = []  # at low level a free hit costs more than Elbereth saves
            if melee and not on_e and t - self.e_fail_t > 15:
                self.engrave()
                self.e_hp = hp
                return None
            if on_e and melee and hp >= self.e_hp - 1:
                self.e_hp = hp
                g.keys("ms")
                self.handle()
                if (g.obs.stats.time or 0) - self.e_t > 25:
                    self.elbereth_at = None  # re-engrave occasionally
                return None
            self.e_hp = hp
        # stair camping: on the arrival up stairs, let hostiles come to us
        arr = L.get("arrive")
        if (arr and h == (arr[0], arr[1]) and [arr[0], arr[1]] in L.get("up", [])
                and hostiles and not adj and L.get("camp", 0) < 25 and (s.depth or 0) > 1):
            near = [p for p in hostiles if max(abs(p[0] - h[0]), abs(p[1] - h[1])) <= 7]
            if near:
                L["camp"] = L.get("camp", 0) + 1
                g.press("s")
                self.handle()
                return None
        if adj:
            self.attack(adj[0])
            return None
        eye = self.eye_adjacent()
        if eye is not None and not L.get("no_dagger"):
            if self.throw_at(eye):
                return None
            L["no_dagger"] = True
        if eye is not None:
            L["eye_n"] = L.get("eye_n", 0) + 1
            others = [p for p in hostiles if o.cell(*p).char != "e"]
            if L["eye_n"] > 30 and not others and hp >= hpm * 0.9 and (s.xl or 1) >= 9:
                rl = look(g, eye[0], eye[1])
                self.handle()
                if "floating eye" in rl.text:
                    # passive paralysis only if it survives the hit
                    self.event("meleeing blocking %s" % rl.text[-30:])
                    L["eye_n"] = 0
                    self.attack(eye)
                    return None

        if hostiles and not crowd:
            prev0, dist0 = self.bfs(set())
            near = [p for p in hostiles if p in dist0 and dist0[p] <= 7]
            if near:
                tgt = min(near, key=lambda p: dist0[p])
                self.go(prev0, tgt)
                return None


        # rest when hurt
        want = 0.5 if not self.want_down_now() else 0.7
        if hp < hpm * want and L.get("rest_fail", 0) < 30:
            before = hp
            if hostiles and t - self.e_fail_t > 15:
                if not on_e:
                    self.engrave()
                    return None
                g.keys("ms")
                self.handle()
            else:
                self.rest(15)
            if (g.obs.stats.hp or 0) <= before:
                L["rest_fail"] = L.get("rest_fail", 0) + 1
            return None
        if hp * 2 >= hpm:
            L["rest_fail"] = 0

        r = self.dig_logic(h, L)
        if r:
            return None
        if self.try_corpse():
            return None
        if self.oracle_logic(h, L, hostiles):
            return None
        ft = self.food_target()
        if ft is not None and ft == h:
            self.lev()["food_seen"]["%d,%d" % h] = False
            g.press(",")
            need = g.need
            if isinstance(need, MenuNeed):
                frows = [r for r in g.menu_rows() if r.selectable and is_food(r.text)]
                g.select(frows)
            self.handle()
            self.event("pickup at food spot: %s" % [m.text for m in g.obs.messages][:2])
            if any("unpaid" in m.text or "zorkmid" in m.text for m in g.obs.messages):
                self.drop_unpaid()
            return None
        if ft is not None:
            pf, df = self.bfs(set())
            if ft in df:
                self.go(pf, ft)
                return None

        self.trap_scan()

        # stuck in the main dungeon with a known Mines branch: use the Mines
        depth = s.depth or 0
        if (not self.st["in_mines"] and self.st.get("mines_seen") and not self.st.get("pick")
                and not self.st.get("mines_forced") and 2 <= depth <= 6
                and t - L["t0"] > 800 and L.get("exhausted")):
            pq, dq = self.bfs(set())
            if not [q for q in L["down"] if (q[0], q[1]) in dq
                    and q not in L.get("mines_down", [])]:
                self.st["mines_forced"] = True
                self.event("stuck in Doom: forcing the Mines route")
        if (self.st.get("mines_forced") and not self.st["in_mines"]
                and not L.get("mines_down")):
            ups = [(q[0], q[1]) for q in L.get("up", [])]
            if h in ups:
                self.event("climbing toward the Mines branch")
                g.press("<")
                self.handle()
                return None
            pq, dq = self.bfs(set())
            ru = [q for q in ups if q in dq]
            if ru:
                self.go(pq, ru[0])
                return None

        # Sokoban: a second up staircase on a main-dungeon level 6-10
        depth = s.depth or 0
        if (not self.st["in_mines"] and not self.st["soko"] and 6 <= depth <= 10):
            arr = L.get("arrive")
            ups = [(p[0], p[1]) for p in L.get("up", []) if p != arr
                   and p not in L.get("not_soko", [])]
            if len(L.get("up", [])) < 2:
                ups = []
            if ups:
                if h in ups:
                    self.event("going up to Sokoban?")
                    self.soko_try = (self.lkey(), h)
                    d0 = s.depth
                    g.press("<")
                    self.handle()
                    if g.obs.stats.depth == d0:
                        L["up"] = [q for q in L["up"] if (q[0], q[1]) != h]
                    return None
                prevu, distu = self.bfs(set())
                ru = [p for p in ups if p in distu]
                if ru:
                    self.go(prevu, ru[0])
                    return None

        # stairs / goals
        downs = self.down_targets()
        prev, dist = self.bfs(self.avoid)
        if downs:
            if h in downs:
                d0 = s.depth
                yellow = o.cell(*h).color == "yellow" or [h[0], h[1]] in L.get("yellow", [])
                trap = self.trapinfo.get(h, "other") != "other"
                if not trap:
                    self.last_down = (self.lkey(), h)
                    self.pressed_down = True
                else:
                    self.last_down = None
                g.press(">")
                self.handle()
                if g.obs.stats.depth == d0 and trap:
                    self.event("trap '>' failed at %s: %s" % (h, [m.text for m in g.obs.messages]))
                    self.trapinfo[h] = "other"
                if g.obs.stats.depth == d0 and not trap:
                    self.event("'>' failed at %s: %s" % (h, [m.text for m in g.obs.messages]))
                    L["down"] = [p for p in L["down"] if tuple(p) != h]
                return None
            reach = [p for p in downs if p in dist]
            if reach:
                sgoal = min(reach, key=lambda p: dist[p])
                self.go(prev, sgoal)
                return None
            pe, de = self.bfs(self.avoid, allow_e=True)
            reach = [p for p in downs if p in de]
            if reach and L.get("exhausted"):
                sgoal = min(reach, key=lambda p: de[p])
                self.go(pe, sgoal)
                return None

        goal = self.frontier(dist)
        if goal is not None:
            self.go(prev, goal)
            return None
        L["empty_n"] = L.get("empty_n", 0) + 1
        if not L.get("exhausted") and L["empty_n"] >= 4:
            L["exhausted"] = True
            self.event("level exhausted (frontier empty) dist=%d ex=%d bad=%d" % (len(dist), len(L["explored"]), len(L["bad"])))
            rows = o.rows()
            for y in range(21):
                line = ""
                for x in range(80):
                    if (x, y) in dist:
                        line += "*" if [x, y] in L["explored"] else "o"
                    else:
                        line += rows[y][x]
                if line.strip():
                    log("DBG %2d %s" % (y, line))
            return None
        # search
        sp = self.search_spot(dist)
        if sp is None:
            if not L.get("nosearch"):
                self.event("nothing to search")
                L["nosearch"] = True
            self.rest(10)
            return None
        if sp == h:
            self.rest(10)
            key = "%d,%d" % h
            L["searched"][key] = L["searched"].get(key, 0) + 10
            # searching found something new? let the frontier pick it up
            L["exhausted_n"] = L.get("exhausted_n", 0) + 1
            return None
        self.go(prev, sp)
        return None

    def go(self, prev: dict[Pos, Pos | None], goal: Pos) -> None:
        g = self.g
        h = g.obs.hero
        assert h is not None
        if goal == self.stuck_goal and h == self.last_pos:
            self.stuck_n += 1
        else:
            if goal != self.stuck_goal:
                self.stuck_n = 0
            self.stuck_goal = goal
        self.last_pos = h
        if self.stuck_n >= 6:
            L = self.lev()
            if [goal[0], goal[1]] not in L["down"]:
                L["bad"].append([goal[0], goal[1]])
            try:
                n0 = self.first_step(prev, goal)
                if n0 != goal and [n0[0], n0[1]] not in L["down"]:
                    L["bad"].append([n0[0], n0[1]])
            except KeyError:
                pass
            self.event("blacklist %s (%s)" % (goal, [m.text for m in g.obs.messages]))
            self.stuck_n = 0
            if self.stuck_n > 0:
                pass
            return
        self.ghist.append((goal, h))
        if len(self.ghist) >= 24:
            gs = set(a for a, _ in self.ghist)
            hs = set(b for _, b in self.ghist)
            if len(gs) <= 2 and len(hs) <= 2:
                L = self.lev()
                downs = [tuple(q) for q in L["down"]]
                for a in gs:
                    if a not in downs:
                        L["bad"].append([a[0], a[1]])
                self.event("oscillation; blacklist %s" % (gs,))
                self.ghist.clear()
                self.rest(5)
                return
        n = self.first_step(prev, goal)
        self.trace.append("T%s %s->%s via %s '%s'" % (g.obs.stats.time, h, goal, n, g.obs.cell(*n).char))
        c = g.obs.cell(*n)
        if c.char == "+" and c.color == "brown" and n in self.locked and any(
                "Closed for inventory" in m.text for m in g.log.last(60)):
            self.lev()["closed_shop"] = True
        if c.char == "+" and c.color == "brown" and n in self.locked and (
                self.st["in_mines"] or self.lev().get("closed_shop")):
            # kicking doors in Minetown angers the watch: never
            L0 = self.lev()
            L0["bad"].append([n[0], n[1]])
            return
        if c.char == "+" and c.color == "brown" and n in self.locked:
            g.press("^D")
            if isinstance(g.need, KeyNeed) and g.need.kind == "direction":
                g.press(DIRS[(n[0] - h[0], n[1] - h[1])])
            self.handle()
            return
        cn = g.obs.cell(*n)
        if cn.char == "e" and not (g.obs.fact(*n) & Fact.PET):
            o2 = g.obs
            hp2, hpm2 = o2.stats.hp or 0, o2.stats.hp_max or 1
            others = [p for p in self.visible_hostiles() if o2.cell(*p).char != "e"]
            rl = look(g, n[0], n[1])
            self.handle()
            Le = self.lev()
            Le["eye_wait"] = Le.get("eye_wait", 0) + 1
            if ("floating eye" in rl.text and hp2 >= hpm2 * 0.9 and not others
                    and ((o2.stats.xl or 1) >= 9 or Le["eye_wait"] > 300)):
                self.event("eye on the path to %s: meleeing it" % (goal,))
                self.attack(n)
            else:
                self.rest(1)
            return
        if cn.char in MON and n != goal and not (g.obs.fact(*n) & Fact.PET):
            # a monster stands on the path: peaceful ones get waited out
            if self.peaceful.get(n, -99) >= (g.obs.stats.time or 0) - 1 or self.is_peaceful(n):
                self.rest(1)
                return
        cur = g.log.cursor
        self.step_to(n)
        for m in g.log.since(cur):
            if "Welcome to" in m.text and g.obs.hero == n:
                L0 = self.lev()
                L0.setdefault("noenter", []).append([n[0], n[1]])
                self.event("shop entrance at %s: stepping back out" % (n,))
                back = DIRS.get((h[0] - n[0], h[1] - n[1]))
                if back and g.at_command:
                    g.press(back)
                    self.handle()
                break
            if is_food(m.text) and m.text.startswith("You see here") and not self.near_shk(n):
                self.lev().setdefault("food_seen", {})["%d,%d" % n] = False
                g.press(",")
                self.handle()
                self.event("picked up food: %s" % m.text)
                if any("unpaid" in x.text or "zorkmid" in x.text for x in g.obs.messages):
                    self.drop_unpaid()
            if (m.text.startswith("You see here") and "gold piece" in m.text
                    and not self.st.get("oracle") and (g.obs.stats.gold or 0) < 60):
                g.press(",")
                self.handle()
                self.event("gold: %s ($%s)" % (m.text, g.obs.stats.gold))
            if m.text in ("You see here a dagger.", "You see here 2 daggers."):
                g.press(",")
                self.handle()
                self.lev()["no_dagger"] = False
                self.event("picked up dagger")
            if "locked" in m.text:
                self.locked.add(n)
            if ("in vain" in m.text or "cannot move it" in m.text
                    or "You try to move the boulder" in m.text) and [n[0], n[1]] not in self.lev()["down"]:
                self.lev()["bad"].append([n[0], n[1]])
            if "You stop" in m.text or "in vain" in m.text or "You try to move" in m.text:
                pass

    def run(self) -> str:
        g = self.g
        why = "limit"
        try:
            while True:
                if time.time() - self.t0 > WALL_LIMIT:
                    why = "wall"
                    break
                if self.steps >= STEP_LIMIT:
                    why = "steps"
                    break
                self.steps += 1
                d0 = g.obs.stats.depth
                r = self.tick()
                if g.need is not None and g.obs.stats.depth != d0 and g.at_command:
                    self.check_level_change(d0, False)
                if r is not None:
                    why = r
                    break
                if self.steps % 200 == 0:
                    self.save()
        except GameOver as e:
            why = "gameover: %s" % e
        self.save()
        return why


def create(game: Game) -> None:
    for _ in range(40):
        need = game.need
        if need is None:
            return
        if isinstance(need, KeyNeed) and need.kind == "command":
            return
        if isinstance(need, YnNeed):
            if "Shall I pick" in need.prompt:
                game.press("n")
            else:
                game.press("y")
        elif isinstance(need, MenuNeed):
            rows = [r for r in game.menu_rows() if r.selectable]
            texts = [r.text for r in rows]
            want = None
            for cand in ("Valkyrie", "human", "female", "lawful",
                         "No, just start play", "Yes; start game"):
                for r in rows:
                    if r.text.lower().startswith(cand.lower()) or cand.lower() in r.text.lower():
                        want = r
                        break
                if want is not None:
                    break
            log("MENU", texts[:12], "->", want.text if want else None)
            if want is None:
                game.cancel()
            else:
                game.select([want])
        elif isinstance(need, AckNeed):
            game.ack()
        else:
            game.cancel()


def main(game: Game) -> None:
    if not game.at_command and isinstance(game.need, YnNeed) and "Shall I pick" in game.need.prompt:
        create(game)
        game.press("@")
        if "ON" in " ".join(m.text for m in game.obs.messages):
            game.press("@")
        log("autopickup:", [m.text for m in game.obs.messages])
    b = Bot(game)
    if game.at_command and not b.st.get("unpaid_checked_%d" % (game.obs.stats.time or 0)):
        b.drop_unpaid()
    if not b.st.get("chron_checked") and game.at_command:
        b.st["chron_checked"] = True
        log("CHRONICLE:", b.chronicle().replace("\n", " | ")[:300])
    if not b.st.get("apk") and game.at_command:
        for _ in range(2):
            game.press("@")
            txt = " ".join(m.text for m in game.obs.messages)
            log("autopickup:", txt)
            if "OFF" in txt:
                b.st["apk"] = True
                break
    why = b.run()
    o = game.obs if game.need is not None or True else None
    log("STOP:", why, "steps", b.steps)
    try:
        if game.at_command:
            Lx = b.lev()
            log("DIAG down", Lx["down"], "main", Lx.get("main_down"), "want", b.want_down_now(),
                "targets", b.down_targets(), "bad", Lx["bad"], "exhausted", Lx.get("exhausted"),
                "hero", game.obs.hero)
            pd, dd = b.bfs(set())
            log("DIAG reach", [(q, dd.get((q[0], q[1]))) for q in Lx["down"]])
    except Exception as e:  # noqa
        log("diag err", e)
    for tline in b.trace:
        log("TR", tline)
    if o is not None:
        s = o.stats
        log("T", s.time, "Dlvl", s.depth, "XL", s.xl, "HP", s.hp, s.hp_max,
            "hunger", s.hunger, "mines", b.st["in_mines"], "max_depth", b.st["max_depth"])
    if game.ending:
        log("ENDING:", game.ending)
    try:
        print(game.screen())
    except Exception as e:  # noqa
        log("screen err", e)
