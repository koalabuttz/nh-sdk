"""b3op1 agent library: explore, fight, eat, pray, descend."""
from __future__ import annotations

import heapq
import json
import os
from typing import Any

from nhsdk import (AckNeed, Fact, Game, GameOver, KeyNeed, LineNeed, MenuNeed,
                   PositionNeed, YnNeed, here, look, settle, travel_to)

HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HERE, "state.json")
RUNLOG = os.path.join(HERE, "runlog.txt")

DIRS: dict[tuple[int, int], str] = {
    (-1, 0): "h", (1, 0): "l", (0, -1): "k", (0, 1): "j",
    (-1, -1): "y", (1, -1): "u", (-1, 1): "b", (1, 1): "n",
}
ITEM_CHARS = set(')[%?/=!(*"$')
MON_CHARS = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ@&';:~")
FLOOR_CHARS = set(".#<>_{")
SAFE_CORPSES = {
    "jackal", "newt", "sewer rat", "giant rat", "gnome", "gnome lord",
    "gnome king", "dwarf", "hobbit", "fox", "coyote", "gecko", "lichen",
    "hill orc", "mordor orc", "uruk-hai", "goblin", "hobgoblin", "orc",
    "dingo", "pony", "horse", "rothe", "iguana", "giant beetle", "jackalwere",
    "wererat", "gnoll", "monkey", "ape", "yak", "bugbear", "dwarf lord",
    "giant bat", "bat", "acid blob", "crocodile", "baby crocodile", "lizard",
    "grid bug", "woodchuck", "rabbit", "quivering blob", "werejackal",
    "large kobold", "kobold", "kobold lord",
}
# kobolds are poisonous; drop them
SAFE_CORPSES -= {"large kobold", "kobold", "kobold lord", "werejackal",
                 "wererat", "jackalwere"}


BAD_CORPSE_WORDS = ("cockatrice", "chickatrice", "green slime", "Medusa", "chameleon",
                    "were", "human", "kitten", "housecat", "large cat", "little dog",
                    "dog", "zombie", "mummy", "kobold", "nymph", "leprechaun",
                    "lich", "wraith", "ghoul", "Woodland-elf", "Green-elf", "Grey-elf",
                    "elf", "watchman", "shopkeeper", "priest", "nurse", "doppelganger",
                    "mind flayer", "tengu", "yellow light", "black light", "bat",
                    "mold", "violet fungus", "lizard", "giant beetle", "homunculus",
                    "quantum mechanic", "chickatrice")


def corpse_ok(name: str) -> bool:
    if name in SAFE_CORPSES:
        return True
    return not any(w in name for w in BAD_CORPSE_WORDS)


def logw(text: str) -> None:
    with open(RUNLOG, "a") as f:
        f.write(text + "\n")


def load_state() -> dict[str, Any]:
    if os.path.exists(STATE):
        with open(STATE) as f:
            d: dict[str, Any] = json.load(f)
            return d
    return {"last_pray": -2000, "levels": {}}


def save_state(st: dict[str, Any]) -> None:
    with open(STATE, "w") as f:
        json.dump(st, f)


class Agent:
    def __init__(self, game: Game) -> None:
        self.g = game
        self.st = load_state()
        self.depth = -1
        self.visited: set[tuple[int, int]] = set()
        self.doors: set[tuple[int, int]] = set()
        self.stairs: tuple[int, int] | None = None
        self.mines_stairs: set[tuple[int, int]] = set()
        self.blocked: dict[tuple[tuple[int, int], tuple[int, int]], int] = {}
        self.bad_cells: set[tuple[int, int]] = set()
        self.searched: dict[tuple[int, int], int] = {}
        self.level_start = 0
        self.kills: list[tuple[int, str, tuple[int, int]]] = []
        self.peaceful: dict[tuple[int, int], int] = {}
        self.cursor = game.log.cursor
        self.events: list[str] = []
        self.no_food = False
        self.elbereth_turn = -100
        self.stop_reason = ""
        self.allow_mines = bool(self.st.get("allow_mines", False))

    # ------------------------------------------------------------ basics
    def hero(self) -> tuple[int, int] | None:
        o = self.g.obs
        h = o.hero
        if h is None and self.g.at_command:
            return o.cursor
        return h

    def lasttext(self) -> str:
        la = self.g.last
        return la.text if la is not None else ""

    @property
    def turn(self) -> int:
        return self.g.obs.stats.time or 0

    def note(self, s: str) -> None:
        line = "T%d D%s: %s" % (self.turn, self.g.obs.stats.depth, s)
        self.events.append(line)
        logw(line)

    def drain_messages(self) -> list[str]:
        new = self.g.log.since(self.cursor)
        self.cursor = self.g.log.cursor
        out = [m.text for m in new]
        for t in out:
            logw("   msg T%d: %s" % (self.turn, t))
            if "feverish" in t:
                self.st["lycan"] = True
                self.note("LYCANTHROPY contracted")
            if "purified" in t:
                self.st["lycan"] = False
            if "You turn into" in t or "You feel a change coming over you" in t:
                self.st["poly"] = True
            if "return to human form" in t:
                self.st["poly"] = False
            if "stole" in t and "shield" in t:
                ws = self.worn_slots(); ws.discard("shield"); self.st["worn"] = sorted(ws)
            if t.startswith("You kill") or t.startswith("You destroy"):
                name = t.split("the ", 1)[-1].rstrip("!.")
                self.kills.append((self.turn, name, self.last_target))
        return out

    last_target: tuple[int, int] = (0, 0)

    def handle_needs(self) -> bool:
        """Answer non-command needs. False if something unknown blocks."""
        g = self.g
        for _ in range(40):
            need = g.need
            if need is None:
                raise GameOver("closed")
            if isinstance(need, KeyNeed) and need.kind == "command":
                return True
            if isinstance(need, AckNeed):
                g.ack()
            elif isinstance(need, MenuNeed):
                if need.mode == "none":
                    g.select([])
                else:
                    self.note("cancel menu")
                    g.cancel()
            elif isinstance(need, YnNeed):
                p = need.prompt
                if p.startswith("Do you want"):
                    g.press("n")
                elif "Really step" in p or "Really " in p and "onto" in p:
                    g.press("y")
                elif "vapor cloud" in p:
                    g.press("y")
                elif "cloud" in p:
                    g.press("n")
                    if self.last_target:
                        self.bad_cells.add(self.last_target)
                elif "Continue eating" in p:
                    g.press("n")
                else:
                    self.note("cancel yn: " + p)
                    g.cancel()
            elif isinstance(need, LineNeed):
                self.note("cancel line: " + need.prompt)
                g.cancel()
            else:
                self.note("cancel need: %s" % (need,))
                g.cancel()
        return False

    # ------------------------------------------------------------ map
    def new_level_check(self) -> None:
        d = self.g.obs.stats.depth or 0
        if d != self.depth:
            self.save_level()
            self.depth = d
            lv = self.st["levels"].get(str(d))
            if lv:
                self.visited = {tuple(c) for c in lv["visited"]}
                self.doors = {tuple(c) for c in lv["doors"]}
                self.searched = {(int(k.split(",")[0]), int(k.split(",")[1])): v
                                 for k, v in lv["searched"].items()}
                self.level_start = lv["start"]
                s = lv.get("stairs")
                self.stairs = (s[0], s[1]) if s else None
                self.mines_stairs = {tuple(c) for c in lv.get("mines", [])}
            else:
                self.visited = set()
                self.doors = set()
                self.searched = {}
                self.level_start = self.turn
                self.stairs = None
                self.mines_stairs = set()
                self.note("arrived on new level %d" % d)
            self.blocked = {}
            self.bad_cells = set()
            self.peaceful = {}
            self.upstairs = None

    def save_level(self) -> None:
        if self.depth < 0:
            return
        self.st["levels"][str(self.depth)] = {
            "visited": sorted(self.visited), "doors": sorted(self.doors),
            "searched": {"%d,%d" % k: v for k, v in self.searched.items()},
            "start": self.level_start,
            "stairs": list(self.stairs) if self.stairs else None,
            "mines": sorted(self.mines_stairs),
        }
        save_state(self.st)

    def scan(self) -> None:
        o = self.g.obs
        for y in range(21):
            row = o.cells[y]
            for x in range(80):
                c = row[x]
                if c.char in "|-+" and c.color == "brown":
                    self.doors.add((x, y))
                if c.char == "<":
                    self.upstairs = (x, y)
                if c.char == ">" and (x, y) not in self.mines_stairs:
                    if self.stairs is None:
                        self.stairs = (x, y)
        if self.stairs in self.mines_stairs:
            self.stairs = None
        h = self.hero()
        if h is not None:
            self.visited.add(h)

    def all_down(self) -> list[tuple[int, int]]:
        return self.g.obs.find(">")

    def is_monster(self, x: int, y: int) -> bool:
        o = self.g.obs
        c = o.cell(x, y)
        if c.char not in MON_CHARS:
            return False
        f = o.fact(x, y)
        if f & (Fact.HERO | Fact.STATUE):
            return False
        return True

    def passable(self, x: int, y: int) -> bool:
        if not (0 <= x < 80 and 0 <= y < 21):
            return False
        if (x, y) in self.bad_cells:
            return False
        c = self.g.obs.cell(x, y)
        ch = c.char
        if ch in FLOOR_CHARS:
            if ch == "#" and c.color == "green":
                return False  # tree
            return True
        if ch in ITEM_CHARS:
            return True
        if ch in "|-" and (x, y) in self.doors:
            return True
        if ch == "+" and c.color == "brown":
            return True  # closed door, handled on bump
        if ch == "+":
            return True  # spellbook
        if ch == "^":
            return True
        if ch in MON_CHARS:
            return True
        if ch in "0`":
            return True
        return False

    def cost(self, x: int, y: int) -> int:
        c = self.g.obs.cell(x, y)
        if c.char in "^\"":
            return 40
        if c.char in "0`":
            return 15
        if self.is_monster(x, y):
            if self.g.obs.fact(x, y) & Fact.PET:
                return 2
            return 8
        if c.char == "+" and c.color == "brown":
            return 3
        return 1

    def is_door(self, p: tuple[int, int]) -> bool:
        if p in self.doors:
            return True
        c = self.g.obs.cell(*p)
        return c.char in "|-+" and c.color == "brown"

    def can_step(self, a: tuple[int, int], b: tuple[int, int]) -> bool:
        bt = self.blocked.get((a, b))
        if bt is not None and self.turn - bt < 40:
            return False
        if not self.passable(*b):
            return False
        dx, dy = b[0] - a[0], b[1] - a[1]
        if dx != 0 and dy != 0:
            if self.is_door(a) or self.is_door(b):
                return False
        c = self.g.obs.cell(*b)
        if (c.char == "e" and not (c.color == "gray" and (self.g.obs.stats.hp or 0) >= 26)) or (self.is_monster(*b) and b in self.peaceful
                             and self.peaceful[b] >= self.turn - 3):
            return False
        return True

    def dijkstra(self, start: tuple[int, int]) -> tuple[dict[tuple[int, int], int],
                                                        dict[tuple[int, int], tuple[int, int]]]:
        dist: dict[tuple[int, int], int] = {start: 0}
        prev: dict[tuple[int, int], tuple[int, int]] = {}
        pq: list[tuple[int, tuple[int, int]]] = [(0, start)]
        while pq:
            d, p = heapq.heappop(pq)
            if d > dist.get(p, 1 << 30):
                continue
            for (dx, dy) in DIRS:
                q = (p[0] + dx, p[1] + dy)
                if not self.can_step(p, q):
                    continue
                nd = d + self.cost(*q)
                if nd < dist.get(q, 1 << 30):
                    dist[q] = nd
                    prev[q] = p
                    heapq.heappush(pq, (nd, q))
        return dist, prev

    def frontier(self) -> list[tuple[int, int]]:
        o = self.g.obs
        out = []
        for y in range(21):
            for x in range(80):
                if (x, y) in self.visited or not self.passable(x, y):
                    continue
                if o.cell(x, y).char in "^":
                    continue
                for (dx, dy) in DIRS:
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < 80 and 0 <= ny < 21 and o.cell(nx, ny).char == " ":
                        out.append((x, y))
                        break
        return out

    def first_step(self, prev: dict[tuple[int, int], tuple[int, int]],
                   start: tuple[int, int], goal: tuple[int, int]) -> tuple[int, int]:
        p = goal
        while prev.get(p) != start:
            p = prev[p]
        return p

    # ------------------------------------------------------------ actions
    def step(self, to: tuple[int, int]) -> bool:
        g = self.g
        h = self.hero()
        assert h is not None
        d = (to[0] - h[0], to[1] - h[1])
        key = DIRS[d]
        c = g.obs.cell(*to)
        self.last_target = to
        m = g.mark()
        g.press(key)
        if isinstance(g.need, YnNeed) and "Really attack" in g.need.prompt:
            g.press("n")
            self.peaceful[to] = self.turn
            self.note("peaceful in the way at %s" % (to,))
            return False
        self.handle_needs()
        out = g.since(m)
        txt = out.text
        if "locked" in txt:
            self.kick(key, to)
            return False
        if out.moved:
            return True
        if c.char == "+" and c.color == "brown":
            if out.took_time:
                return False
        if out.took_time is not True and not out.moved:
            self.blocked[(h, to)] = self.turn
            if "You are carrying too much" in txt or out.quiet:
                pass
        return False

    def kick(self, key: str, to: tuple[int, int]) -> None:
        g = self.g
        for _ in range(15):
            if not g.at_command:
                self.handle_needs()
            m = g.mark()
            g.press("^D")
            if isinstance(g.need, KeyNeed) and g.need.kind == "direction":
                g.press(key)
            self.handle_needs()
            t = g.since(m).text
            self.note("kick: " + t.replace("\n", " / "))
            c = g.obs.cell(*to)
            if c.char != "+":
                return
            tl = t.lower()
            if "whamm" not in tl and "thwack" not in tl:
                break
            if self.hostile_adjacent():
                return
        c = g.obs.cell(*to)
        if c.char == "+":
            self.bad_cells.add(to)

    FOOD_WORDS = ("food ration", "cram", "lembas", "apple", "orange", "banana",
                  "melon", "carrot", "pancake", "fortune cookie", "candy bar",
                  "slime mold", "kelp", "royal jelly", "cream pie", "ration",
                  "meatball", "meat stick", "egg", "fig", "pear")

    ARMOR_WORDS = ("ring mail", "scale mail", "chain mail", "splint mail",
                   "banded mail", "plate mail", "mithril-coat", "studded leather armor",
                   "leather armor", "small shield", "large shield", "orcish shield",
                   "uruk-hai shield", "roundshield", "elven shield", "orcish helm",
                   "dwarvish iron helm", "elven leather helm", "hard hat")

    def wanted(self, text: str) -> str:
        t = text.lower()
        if "for sale" in t or "corpse" in t or " tin" in t or "unpaid" in t:
            return ""
        if ("dagger" in t or "spear" in t) and "cursed" not in t and "dwarvish" not in t:
            return "dagger"
        if any(w in t for w in self.FOOD_WORDS):
            return "food"
        if any(w in t for w in self.ARMOR_WORDS):
            slot = "body"
            if "shield" in t:
                slot = "shield"
            elif "helm" in t or "hard hat" in t:
                slot = "helm"
            if slot in self.worn_slots():
                return ""
            return "armor"
        return ""

    def worn_slots(self) -> set[str]:
        ws = self.st.get("worn")
        if isinstance(ws, list):
            return set(ws)
        return {"shield"}

    def pickup_food(self, msgs: list[str]) -> None:
        g = self.g
        txt = " ".join(msgs)
        tl = txt.lower()
        if "you see here" not in tl and "several" not in tl and "things that are here" not in tl:
            return
        if not self.wanted(txt) and "several" not in tl and "things that are here" not in tl:
            return
        if self.visible_hostiles(3):
            return
        m = g.mark()
        g.press(",")
        for _ in range(4):
            need = g.need
            if isinstance(need, MenuNeed):
                want = [r for r in g.menu_rows() if r.selectable and self.wanted(r.text)]
                if want:
                    g.select(want)
                else:
                    g.cancel()
            elif isinstance(need, YnNeed) and need.prompt.lower().startswith("pick up"):
                g.press("y" if self.wanted(need.prompt) else "n")
            else:
                break
        self.handle_needs()
        t = g.since(m).text
        if t:
            self.note("pickup: " + t.replace("\n", " / "))
            self.no_food = False
        for line in t.split("\n"):
            if len(line) > 4 and line[1:4] == " - " and self.wanted(line) == "armor":
                self.wear(line[0], line)
        inv = self.inventory()
        if not any("weapon in" in x[1] for x in inv):
            sp = [x[0] for x in inv if "spear" in x[1]] or [x[0] for x in inv if "dagger" in x[1]]
            if sp:
                g.press("w")
                if isinstance(g.need, YnNeed):
                    g.press(sp[0])
                self.handle_needs()
                self.note("wield %s: %s" % (sp[0], self.lasttext()))

    def wear(self, letter: str, desc: str) -> None:
        g = self.g
        m = g.mark()
        g.press("W")
        if isinstance(g.need, YnNeed) and g.need.letters is not None:
            if letter in g.need.letters:
                g.press(letter)
            else:
                g.cancel()
        self.handle_needs()
        for _ in range(8):
            if self.g.at_command:
                break
            self.handle_needs()
        t = g.since(m).text
        self.note("wear %s: %s" % (letter, t.replace("\n", " / ")))
        d = desc.lower()
        slot = "shield" if "shield" in d else "helm" if ("helm" in d or "hard hat" in d) else "body"
        if "You are now wearing" in t or "You finish your dressing" in t or "now wearing" in t \
                or "You put on" in t or "finish" in t:
            ws = self.worn_slots()
            ws.add(slot)
            self.st["worn"] = sorted(ws)
            save_state(self.st)
        else:
            g.press("d")
            if isinstance(g.need, YnNeed):
                g.press(letter)
            self.handle_needs()

    def hostile_adjacent(self) -> list[tuple[int, int]]:
        o = self.g.obs
        h = self.hero()
        if h is None:
            return []
        out = []
        for (dx, dy) in DIRS:
            p = (h[0] + dx, h[1] + dy)
            if not (0 <= p[0] < 80 and 0 <= p[1] < 21):
                continue
            if not self.is_monster(*p):
                continue
            if o.fact(*p) & Fact.PET:
                continue
            if p in self.peaceful and self.peaceful[p] >= self.turn - 1:
                continue
            out.append(p)
        return out

    def visible_hostiles(self, radius: int = 7) -> list[tuple[int, int]]:
        o = self.g.obs
        h = self.hero()
        if h is None:
            return []
        out = []
        for y in range(max(0, h[1] - radius), min(21, h[1] + radius + 1)):
            for x in range(max(0, h[0] - radius), min(80, h[0] + radius + 1)):
                if self.is_monster(x, y) and not (o.fact(x, y) & Fact.PET):
                    if (x, y) in self.peaceful:
                        continue
                    out.append((x, y))
        return out

    def check_peaceful(self, p: tuple[int, int]) -> bool:
        r = look(self.g, p[0], p[1])
        self.handle_needs()
        t = r.text
        t = "\n".join(x for x in t.split("\n") if not x.startswith("Pick a"))
        if "peaceful" in t or "tame" in t:
            self.peaceful[p] = self.turn
            self.last_look = t
            return True
        self.last_look = t
        return False

    last_look = ""

    def attack(self, p: tuple[int, int]) -> None:
        g = self.g
        h = self.hero()
        assert h is not None
        c = g.obs.cell(*p)
        if c.char == "e" and c.color in ("blue",):
            self.note("floating eye adjacent, not meleeing")
            self.peaceful[p] = self.turn + 50
            return
        if c.char == "e" and c.color == "gray" and (self.g.obs.stats.hp or 0) < 26:
            self.note("gas spore adjacent, backing off")
            self.peaceful[p] = self.turn + 50
            return
        if self.check_peaceful(p):
            self.note("peaceful: %s" % self.last_look)
            return
        if c.char == "n" and ("asleep" in self.last_look or "can't move" in self.last_look):
            self.peaceful[p] = self.turn + 20
            self.note("sleeping nymph, leaving it")
            return
        key = DIRS[(p[0] - h[0], p[1] - h[1])]
        self.last_target = p
        g.press("F")
        if isinstance(g.need, KeyNeed):
            g.press(key)
        self.handle_needs()

    # ------------------------------------------------------------ inventory
    def inventory(self) -> list[tuple[str, str, str]]:
        g = self.g
        g.press("i")
        rows = []
        if isinstance(g.need, MenuNeed):
            for r in g.menu_rows():
                if r.selectable and r.key is not None:
                    rows.append((chr(r.key), r.text, r.icon.char if r.icon else ""))
        if not g.at_command:
            g.cancel()
        self.handle_needs()
        return rows

    def eat(self) -> bool:
        g = self.g
        g.press("e")
        ate = False
        for _ in range(6):
            need = g.need
            if isinstance(need, YnNeed) and "corpse here" in need.prompt:
                nm = need.prompt.split("There is ", 1)[-1].split(" corpse")[0]
                nm = nm.replace("an ", "", 1) if nm.startswith("an ") else nm.replace("a ", "", 1)
                hh = self.hero()
                fresh = any(k[1] == nm and k[2] == hh and self.turn - k[0] < 25 for k in self.kills)
                canine = nm in ("jackal", "coyote", "fox", "dingo", "wolf", "sewer rat",
                                "giant rat", "warg", "winter wolf cub")
                if corpse_ok(nm) and fresh and not (self.st.get("lycan") and canine) \
                        and not self.st.get("poly"):
                    g.press("y")
                    ate = True
                    break
                g.press("n")
            elif isinstance(need, YnNeed) and "here; eat" in need.prompt and \
                    "corpse" not in need.prompt and "glob" not in need.prompt \
                    and not any(q != self.hero() for q in self.g.obs.find("@")):
                g.press("y")
                ate = True
                break
            elif isinstance(need, YnNeed) and need.letters is not None:
                foods = [l for (l, txt, ch) in self.inventory_cache
                         if ch == "%" and "corpse" not in txt and l in need.letters]
                if not foods:
                    g.cancel()
                    break
                g.press(foods[0])
                ate = True
                break
            else:
                break
        self.handle_needs()
        self.note("eat -> %s: %s" % (ate, self.lasttext().replace("\n", " / ")))
        return ate

    inventory_cache: list[tuple[str, str, str]] = []

    def pray(self) -> str:
        g = self.g
        m = g.mark()
        g.press("#")
        g.type("pray")
        if isinstance(g.need, YnNeed):
            g.press("y")
        self.handle_needs()
        self.st["last_pray"] = self.turn
        save_state(self.st)
        t = g.since(m).text
        self.note("PRAY: " + t.replace("\n", " / "))
        return t

    def can_pray(self) -> bool:
        return self.turn > 200 and self.turn - int(self.st["last_pray"]) > 1000

    def engrave_elbereth(self) -> None:
        g = self.g
        g.press("E")
        for _ in range(8):
            need = g.need
            if isinstance(need, YnNeed) and need.letters is not None:
                g.press("-")
            elif isinstance(need, YnNeed) and "add to" in need.prompt:
                g.press("n")
            elif isinstance(need, YnNeed) and "Do you want to" in need.prompt:
                g.press("n")
            elif isinstance(need, LineNeed):
                g.type("Elbereth")
            elif isinstance(need, AckNeed):
                g.ack()
            else:
                break
        self.handle_needs()
        self.elbereth_turn = self.turn
        t = self.lasttext()
        ok = "Elbereth" in self.g.log.last(8).__repr__() or True
        self.note("engraved Elbereth %s" % ok)

    # ------------------------------------------------------------ high level
    def try_throw(self) -> bool:
        """Throw a dagger at a floating eye in line. True if a throw happened."""
        g = self.g
        o = g.obs
        h = self.hero()
        if h is None:
            return False
        target = None
        for y in range(max(0, h[1] - 6), min(21, h[1] + 7)):
            for x in range(max(0, h[0] - 6), min(80, h[0] + 7)):
                c = o.cell(x, y)
                if c.char == "e" and c.color == "blue":
                    dx, dy = x - h[0], y - h[1]
                    if dx == 0 and dy == 0:
                        continue
                    if dx == 0 or dy == 0 or abs(dx) == abs(dy):
                        sx = (dx > 0) - (dx < 0)
                        sy = (dy > 0) - (dy < 0)
                        ok = True
                        px, py = h[0] + sx, h[1] + sy
                        while (px, py) != (x, y):
                            if not self.passable(px, py) or self.is_monster(px, py):
                                ok = False
                                break
                            px, py = px + sx, py + sy
                        if ok:
                            target = (sx, sy)
        if target is None:
            return False
        inv = self.inventory()
        daggers = [l for (l, t, ch) in inv if "dagger" in t and "weapon in" not in t]
        daggers += [l for (l, t, ch) in inv if ch == ")" and "weapon in" not in t
                    and l not in daggers and "spear" not in t]
        daggers += [l for (l, t, ch) in inv if ch == "*" and "gray" not in t and "grey" not in t]
        if not daggers:
            if self.eye_block_since < 0:
                self.eye_block_since = self.turn
            return False
        m = g.mark()
        g.press("t")
        if isinstance(g.need, YnNeed) and g.need.letters is not None:
            if daggers[0] in g.need.letters or True:
                g.press(daggers[0])
        if isinstance(g.need, KeyNeed) and g.need.kind != "command" or \
                isinstance(g.need, KeyNeed) and g.at_command is False:
            g.press(DIRS[target])
        elif isinstance(g.need, KeyNeed):
            pass
        self.handle_needs()
        self.note("throw at floating eye: " + g.since(m).text.replace("\n", " / "))
        return True

    def hero_near_eye(self) -> bool:
        h = self.hero()
        if h is None:
            return False
        return any(max(abs(p[0] - h[0]), abs(p[1] - h[1])) <= 2 for p in self.g.obs.find("e"))

    def wait_turns(self, n: int) -> None:
        g = self.g
        if not self.hostile_adjacent() and not any(
                self.is_monster(self.hero()[0] + dx, self.hero()[1] + dy)  # type: ignore[index]
                for (dx, dy) in DIRS if self.hero() is not None):
            g.count("s", n)
            self.handle_needs()
            return
        for _ in range(n):
            g.press("m")
            if g.at_command:
                g.press("s")
            self.handle_needs()
            if self.hostile_adjacent():
                return

    def overview(self) -> str:
        g = self.g
        g.press("^O")
        parts: list[str] = []
        for _ in range(10):
            need = g.need
            if isinstance(need, AckNeed):
                parts.append(g.text())
                g.ack()
            elif isinstance(need, MenuNeed):
                parts.append("\n".join(r.text for r in g.menu_rows()))
                g.cancel()
            else:
                break
        self.handle_needs()
        return "\n".join(parts)

    def in_mines(self) -> bool:
        txt = self.overview()
        section = ""
        for line in txt.split("\n"):
            if line and not line.startswith(" ") and ":" in line:
                section = line
            if "here" in line.lower() and "you are" in line.lower():
                return "Mines" in section
        return False

    def descend(self) -> bool:
        g = self.g
        h = self.hero()
        g.press(">")
        self.handle_needs()
        self.note("descend: " + self.lasttext().replace("\n", " / "))
        d = (g.obs.stats.depth or 0)
        if not self.allow_mines and 2 <= d <= 5 and self.in_mines():
            self.note("this is the Gnomish Mines: going back up")
            self.overview_log = self.overview()
            g.press("<")
            self.handle_needs()
            self.new_level_check()
            self.st["levels"].pop(str(d), None)
            if h is not None:
                self.mines_stairs.add(h)
                if self.stairs == h:
                    self.stairs = None
            self.save_level()
        return True

    overview_log = ""

    allow_mines = False
    elb_pos: tuple[int, int] | None = None
    elb_hp = 0
    elb_ignored = False
    prev_hp = 0
    nothing = 0
    upstairs: tuple[int, int] | None = None
    last_throw = -1
    eye_waits = 0
    eye_block_since = -1
    search_goal: tuple[int, int] | None = None
    cur_hp = 0

    def under_is_corridor(self, p: tuple[int, int]) -> bool:
        o = self.g.obs
        n = 0
        for (dx, dy) in DIRS:
            q = (p[0] + dx, p[1] + dy)
            if 0 <= q[0] < 80 and 0 <= q[1] < 21 and o.cell(*q).char == "#":
                n += 1
        return n > 0 and not any(
            0 <= p[0] + dx < 80 and 0 <= p[1] + dy < 21
            and o.cell(p[0] + dx, p[1] + dy).char in "|-"
            for (dx, dy) in DIRS)

    def corpse_goal(self) -> tuple[int, int] | None:
        h = self.hero()
        for (t, name, pos) in reversed(self.kills):
            if self.turn - t > 20:
                break
            if corpse_ok(name) and (self.g.obs.cell(*pos).char == "%" or pos == h):
                return pos
        return None

    def search_target(self, dist: dict[tuple[int, int], int]) -> tuple[int, int] | None:
        """Pick a place to search for hidden passages."""
        o = self.g.obs
        best: tuple[int, tuple[int, int]] | None = None
        for p, d in dist.items():
            x, y = p
            ch = o.cell(x, y).char
            if ch not in ".#" and p != self.hero() and ch not in ITEM_CHARS:
                continue
            if p == self.hero() or ch in ITEM_CHARS:
                ch = "#" if self.under_is_corridor(p) else "."
            nwalk = 0
            nwall = 0
            nblank = 0
            for (dx, dy) in DIRS:
                q = (x + dx, y + dy)
                if not (0 <= q[0] < 80 and 0 <= q[1] < 21):
                    continue
                cc = o.cell(*q).char
                if self.passable(*q):
                    nwalk += 1
                elif cc in "|-":
                    nwall += 1
                elif cc == " ":
                    nblank += 1
            score = 0
            if ch == "#" and nwalk <= 1:
                score = 50  # dead end corridor
            elif ch == "." and nwall >= 3:
                blank = 0
                for yy in range(max(0, y - 6), min(21, y + 7)):
                    for xx in range(max(0, x - 8), min(80, x + 9)):
                        if o.cell(xx, yy).char == " ":
                            blank += 1
                score = 5 + nwall + blank // 8
                # prefer walls that face blank space at the map's middle
            else:
                continue
            score -= self.searched.get(p, 0) // 5
            score -= d // 10
            if self.searched.get(p, 0) >= 30:
                continue
            if best is None or score > best[0]:
                best = (score, p)
        return best[1] if best else None

    def play(self, max_iters: int = 3000, stop_depth: int = 99,
             max_turns: int = 100000) -> None:
        g = self.g
        g0 = self.turn
        stuck = 0
        idle = 0
        last_t = -1
        try:
            for it in range(max_iters):
                if self.turn == last_t:
                    idle += 1
                    if idle > 60:
                        self.stop_reason = "idle loop (no time passing)"
                        return
                else:
                    idle = 0
                last_t = self.turn
                if it % 300 == 299:
                    self.bad_cells = set()
                if not self.handle_needs():
                    self.stop_reason = "unhandled need"
                    return
                self.new_level_check()
                self.scan()
                msgs = self.drain_messages()
                o = g.obs
                s = o.stats
                h = self.hero()
                if h is None:
                    self.stop_reason = "no hero"
                    return
                if (s.depth or 0) >= stop_depth:
                    self.stop_reason = "reached stop depth"
                    return
                if self.turn - g0 > max_turns:
                    self.stop_reason = "turn budget"
                    return
                hp, hpmax = s.hp or 0, s.hp_max or 1
                self.prev_hp, prevhp_now = getattr(self, "cur_hp", hp), hp
                self.cur_hp = prevhp_now
                joined = " ".join(msgs)
                if "swallow" in joined or "engulf" in joined:
                    g.press("F")
                    if not g.at_command:
                        g.press("h")
                    continue
                # emergencies
                critical = hp < 6 or hp * 7 < hpmax
                if critical and self.can_pray():
                    self.pray()
                    continue
                hunger = s.hunger
                if self.st.get("lycan") and self.turn - int(self.st["last_pray"]) > 600 \
                        and self.turn > 300:
                    self.pray()
                    continue
                self.pickup_food(msgs)
                gap = self.turn - int(self.st["last_pray"])
                if (hunger == "Weak" and gap > 1000 or hunger in ("Fainting", "Fainted") and gap > 700):
                    self.pray()
                    continue
                adj = self.hostile_adjacent()
                vis0 = self.visible_hostiles(6)
                if hp * 100 < hpmax * 35 and adj and self.upstairs is not None \
                        and (s.depth or 1) > 1:
                    u = self.upstairs
                    if h == u:
                        self.note("escaping upstairs at HP %d" % hp)
                        g.press("<")
                        self.handle_needs()
                        continue
                    if max(abs(u[0] - h[0]), abs(u[1] - h[1])) <= 3:
                        dd, pv = self.dijkstra(h)
                        if u in dd and self.step(self.first_step(pv, h, u)):
                            continue
                elb_ok = not any(o.cell(*q).char in "@A" for q in adj + vis0)
                if self.elb_pos != h:
                    self.elb_ignored = False
                if ((hp * 100 < hpmax * 40 or (len(adj) >= 2 and hp * 100 < hpmax * 60)
                     or (h == self.elb_pos and hp * 100 < hpmax * 70))
                        and (adj or vis0) and not self.elb_ignored and elb_ok):
                    if self.elb_pos != h or self.turn - self.elbereth_turn > 40:
                        self.engrave_elbereth()
                        self.elb_pos = h
                        self.elb_hp = hp
                        continue
                    if hp < self.prev_hp:
                        self.elb_ignored = True
                        self.note("hit while on Elbereth; fighting (HP %d/%d)" % (hp, hpmax))
                    elif hp * 100 < hpmax * 70 and self.elb_hp - hp < hpmax // 4:
                        g.press("m")
                        if g.at_command:
                            g.press("s")
                        self.handle_needs()
                        continue
                    elif self.elb_hp - hp >= hpmax // 4:
                        self.elb_ignored = True
                        self.note("Elbereth ignored; fighting")
                if adj:
                    self.attack(adj[0])
                    continue
                shopkeeper_near = any(max(abs(q[0] - h[0]), abs(q[1] - h[1])) <= 10
                                      for q in o.find("@") if q != h)
                if hunger != "Satiated" and not self.visible_hostiles(4) and not shopkeeper_near:
                    cp = self.corpse_goal()
                    if cp == h:
                        self.inventory_cache = []
                        self.eat()
                        self.kills = [k for k in self.kills if k[2] != h]
                        continue
                    if cp is not None:
                        dd, pv = self.dijkstra(h)
                        if cp in dd:
                            self.step(self.first_step(pv, h, cp))
                            continue
                if hunger is not None and hunger != "Satiated" and not self.no_food:
                    self.inventory_cache = self.inventory()
                    if not self.eat():
                        if not [1 for r in self.inventory_cache if r[2] == "%"]:
                            self.no_food = True
                    continue
                vis = self.visible_hostiles(5)
                if hp * 10 < hpmax * 8 and not vis:
                    g.count("s", 20)
                    self.handle_needs()
                    continue
                # navigation
                dist, prev = self.dijkstra(h)
                hunt = None
                for p in sorted(self.visible_hostiles(6),
                                key=lambda q: max(abs(q[0] - h[0]), abs(q[1] - h[1]))):
                    c = o.cell(*p)
                    if c.char in "en" or p not in dist:
                        continue
                    if p in self.peaceful:
                        continue
                    if self.check_peaceful(p):
                        continue
                    hunt = p
                    break
                if self.turn - self.last_throw > 0 and self.try_throw():
                    self.last_throw = self.turn
                    continue
                if hunt is not None and hp * 2 >= hpmax:
                    logw("  it%d h=%s hunt %s %s" % (it, h, hunt, o.cell(*hunt).char))
                    if self.step(self.first_step(prev, h, hunt)):
                        stuck = 0
                    continue
                goal: tuple[int, int] | None = None
                mode = ""
                level_turns = self.turn - self.level_start
                fr = [p for p in self.frontier() if p in dist]
                xl = s.xl or 1
                dep = s.depth or 1
                want_down = self.stairs is not None and (
                    not fr or level_turns > 700
                    or (xl >= dep + 4 and level_turns > 200))
                if want_down and dep >= 2 and xl <= dep and level_turns < 1500:
                    want_down = False
                if self.stairs is not None and self.no_food and s.hunger is not None \
                        and level_turns > 150 and hp * 10 >= hpmax * 7 and xl >= dep:
                    want_down = True
                if want_down and hp * 10 < hpmax * 7 and not vis:
                    g.count("s", 20)
                    self.handle_needs()
                    continue
                if want_down and self.stairs is not None:
                    if h == self.stairs:
                        self.save_level()
                        if self.descend():
                            continue
                        continue
                    if self.stairs in dist:
                        goal, mode = self.stairs, "stairs"
                if goal is None and fr:
                    goal = min(fr, key=lambda p: dist[p])
                    mode = "explore"
                if goal is None and self.stairs is None and self.mines_stairs:
                    # no main stairs found: accept the mines
                    ms = [p for p in self.mines_stairs if p in dist]
                    if ms and level_turns > 1500:
                        self.allow_mines = True
                        self.st["allow_mines"] = True
                        self.mines_stairs.discard(ms[0])
                        self.stairs = ms[0]
                        self.note("giving up on main stairs; taking the Mines")
                        continue
                if goal is None and want_down and self.stairs is not None and self.stairs not in dist:
                    r = travel_to(g, ">")
                    self.handle_needs()
                    logw("  travel_to > : %s" % r.reason)
                    if r.reason in ("arrived", "stopped"):
                        continue
                if goal is None and self.stairs is not None and self.stairs not in dist:
                    self.wait_turns(5)
                    stuck += 1
                    if stuck < 20:
                        continue
                if goal is None:
                    t = self.search_goal
                    if t is None or t not in dist or self.searched.get(t, 0) >= 30:
                        t = self.search_target(dist)
                        self.search_goal = t
                    if t is None and self.searched and not self.hero_near_eye():
                        self.searched = {k: max(0, v - 20) for k, v in self.searched.items()}
                        self.note("second search pass")
                        t = self.search_target(dist)
                        self.search_goal = t
                    if t is None:
                        self.nothing += 1
                        if self.nothing > 15 and self.hero_near_eye():
                            self.nothing = 5
                            self.eye_waits += 1
                            hh = self.hero()
                            eyes = [p for p in o.find("e") if hh is not None and
                                    max(abs(p[0] - hh[0]), abs(p[1] - hh[1])) == 1]
                            others = [q for q in self.visible_hostiles(8) if o.cell(*q).char != "e"]
                            if (self.eye_waits >= 3 and eyes and s.hunger is None
                                    and hp == hpmax and not others and hh is not None):
                                self.note("LAST RESORT: meleeing the blocking floating eye")
                                e0 = eyes[0]
                                g.press("F")
                                g.press(DIRS[(e0[0] - hh[0], e0[1] - hh[1])])
                                self.handle_needs()
                                continue
                        logw("  nothing: frontier=%s stairs=%s" % (self.frontier()[:10], self.stairs))
                        if self.nothing > 15:
                            self.stop_reason = "nothing to do"
                            return
                        self.blocked = {}
                        self.bad_cells = set()
                        self.wait_turns(10)
                        continue
                    if t == h:
                        g.count("s", 10)
                        self.searched[h] = self.searched.get(h, 0) + 10
                        for (dx, dy) in DIRS:
                            q = (h[0] + dx, h[1] + dy)
                            self.searched[q] = self.searched.get(q, 0) + 4
                        self.handle_needs()
                        continue
                    goal, mode = t, "search"
                if goal == h:
                    self.visited.add(h)
                    continue
                nxt = self.first_step(prev, h, goal)
                logw("  it%d h=%s %s goal=%s next=%s" % (it, h, mode, goal, nxt))
                if self.step(nxt):
                    stuck = 0
                else:
                    stuck += 1
                    if stuck > 30:
                        if mode != "stairs":
                            self.bad_cells.add(goal)
                        else:
                            self.blocked = {}
                            self.bad_cells = set()
                        stuck = 0
        except GameOver:
            self.stop_reason = "GAME OVER"
        finally:
            try:
                self.drain_messages()
            except Exception:
                pass
            self.save_level()
