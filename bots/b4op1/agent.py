"""b4op1 explorer: fight, eat, pray, explore, descend.

Run: nhsdk run b4op1 bots/b4op1/agent.py
Budget per run is read from bots/b4op1/budget.txt (game turns), default 1500.
"""
from __future__ import annotations

import json
from collections import deque
from pathlib import Path
from typing import Any

from nhsdk import (AckNeed, Fact, Game, GameOver, KeyNeed, LineNeed, MenuNeed,
                   PositionNeed, YnNeed, look, settle, travel)

HERE = Path(__file__).parent
STATE = HERE / "state.json"
EVENTS = HERE / "events.log"

DIRS: dict[tuple[int, int], str] = {
    (-1, 0): "h", (1, 0): "l", (0, -1): "k", (0, 1): "j",
    (-1, -1): "y", (1, -1): "u", (-1, 1): "b", (1, 1): "n",
}
ITEMS = set(')[%?/=!("*$')
FLOORISH = set(".#<>_{\\") | ITEMS
MONSTER_EXTRA = set("@&;:'")
AVOID_MELEE = ("floating eye", "gas spore", "peaceful", "tame", "shopkeeper",
               "priest", "watch")
SAFE_CORPSES = {"newt", "jackal", "sewer rat", "giant rat", "gecko", "rabbit",
                "coyote", "fox", "gnome", "gnome lord", "dwarf", "hobbit",
                "lichen", "iguana", "hill orc",
                "Mordor orc", "Uruk-hai", "orc", "goblin", "hobgoblin",
                "pony", "horse", "wolf", "dingo", "large dog",
                "dog", "warg", "rock piercer", "baby crocodile", "crocodile",
                "gnome king", "dwarf lord", "bugbear", "homunculus", "lizard",
                "giant ant", "soldier ant", "fire ant", "kitten",
                "housecat", "jaguar", "lynx", "panther", "imp", "manes",
                "water moccasin", "garter snake", "snake", "cave spider",
                "centipede", "white unicorn", "gray unicorn", "black unicorn",
                "leprechaun", "monkey", "ape", "owlbear", "yeti", "carnivorous ape",
                "giant mimic", "small mimic", "large mimic", "hill giant",
                "stone giant", "rothe"}
GOOD_FOOD = ("food ration", "lembas", "cram ration", "apple", "orange",
             "banana", "carrot", "melon", "fortune cookie", "pancake",
             "cream pie", "candy bar", "slime mold", "K-ration", "C-ration",
             "kelp frond", "eucalyptus", "pear", "lichen corpse",
             "lump of royal jelly", "sprig of wolfsbane", "clove of garlic")


def log_event(game: Game, text: str) -> None:
    s = game.obs.stats
    line = "T%s D%s HP%s/%s XL%s: %s" % (s.time, s.depth, s.hp, s.hp_max, s.xl, text)
    print(line)
    with EVENTS.open("a") as f:
        f.write(line + "\n")


class Agent:
    def __init__(self, game: Game) -> None:
        self.g = game
        self.st: dict[str, Any] = {}
        if STATE.exists():
            self.st = json.loads(STATE.read_text())
        if self.st.get("character") != game.character:
            self.st = {"character": game.character, "last_prayer": -1000,
                       "levels": {}, "max_depth": 1, "worn": ["shield"]}
        self.blocked: set[tuple[int, int]] = set()
        self.look_cache: dict[tuple[int, int, str, int], str] = {}
        self.stuck = 0
        self.last_pos: tuple[int, int] | None = None
        self.no_food = False
        self.kills: list[tuple[str, int, int, int]] = []
        self.elb: tuple[int, int] | None = None
        self.elb_hp = 0
        self.elb_turn = 0
        self.travel_fail = 0
        self.armed = True
        self.dagger = ""
        self.item_target: tuple[int, int, str] | None = None
        self.inv_checked = -1000
        self.worn_slots: set[str] = set(self.st.get("worn", []))
        self.bad_edges: set[tuple[tuple[int, int], tuple[int, int]]] = set()

    # ------------------------------------------------------------ state
    def save(self) -> None:
        STATE.write_text(json.dumps(self.st))

    def lvl(self) -> dict[str, Any]:
        d = str(self.g.obs.stats.depth)
        levels: dict[str, Any] = self.st["levels"]
        if d not in levels:
            levels[d] = {"visited": [], "searched": {}, "arrived": self.turn(),
                         "bad": []}
        lv: dict[str, Any] = levels[d]
        return lv

    def turn(self) -> int:
        return self.g.obs.stats.time or 0

    # ------------------------------------------------------------ map
    def rows(self) -> list[str]:
        return self.g.obs.rows()

    def is_monster(self, x: int, y: int) -> bool:
        c = self.g.obs.cell(x, y)
        f = self.g.obs.fact(x, y)
        if f & (Fact.HERO | Fact.PET | Fact.STATUE):
            return False
        return c.char.isalpha() or c.char in MONSTER_EXTRA

    def passable(self, x: int, y: int) -> bool:
        if not (0 <= x < 80 and 0 <= y < 21):
            return False
        if (x, y) in self.blocked:
            return False
        c = self.g.obs.cell(x, y)
        ch = c.char
        if ch == "#":
            return c.color not in ("green", "cyan")
        if ch in FLOORISH:
            return True
        if ch in "`0":
            return True  # boulder: try to push; a failed push becomes a bad edge
        if ch in "|-" and c.color in ("brown", "yellow"):
            return True  # open door
        if ch == "+" and c.color in ("brown", "yellow"):
            return False  # closed door handled separately
        if ch == "+":
            return True  # spellbook
        if self.g.obs.fact(x, y) & (Fact.HERO | Fact.PET):
            return True
        if ch == "I":
            return True
        return False

    def is_door(self, x: int, y: int) -> bool:
        c = self.g.obs.cell(x, y)
        return c.char in "|-" and c.color in ("brown", "yellow")

    def closed_door(self, x: int, y: int) -> bool:
        if not (0 <= x < 80 and 0 <= y < 21):
            return False
        c = self.g.obs.cell(x, y)
        return c.char == "+" and c.color in ("brown", "yellow")

    def neighbors(self, x: int, y: int) -> list[tuple[int, int]]:
        out = []
        for (dx, dy) in DIRS:
            nx, ny = x + dx, y + dy
            if not self.passable(nx, ny):
                continue
            if dx != 0 and dy != 0:
                if self.is_door(x, y) or self.is_door(nx, ny):
                    continue
            if ((x, y), (nx, ny)) in self.bad_edges:
                continue
            out.append((nx, ny))
        return out

    def bfs(self) -> dict[tuple[int, int], tuple[int, int] | None]:
        hero = self.g.obs.hero
        assert hero is not None
        prev: dict[tuple[int, int], tuple[int, int] | None] = {hero: None}
        q = deque([hero])
        while q:
            p = q.popleft()
            for n in self.neighbors(*p):
                if n in prev:
                    continue
                c = self.g.obs.cell(*n)
                if c.char == "^":
                    continue
                prev[n] = p
                q.append(n)
        return prev

    def first_step(self, prev: dict[tuple[int, int], tuple[int, int] | None],
                   target: tuple[int, int]) -> tuple[int, int] | None:
        cur = target
        hero = self.g.obs.hero
        while prev.get(cur) is not None and prev[cur] != hero:
            p = prev[cur]
            assert p is not None
            cur = p
        if prev.get(cur) is None:
            return None
        return cur

    def mark_visited(self) -> None:
        hero = self.g.obs.hero
        if hero is None:
            return
        lv = self.lvl()
        vis = set(map(tuple, lv["visited"]))
        x, y = hero
        added = False
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                p = (x + dx, y + dy)
                if p not in vis:
                    vis.add(p)
                    added = True
        if added:
            lv["visited"] = [list(p) for p in vis]

    def visited(self) -> set[tuple[int, int]]:
        return set((p[0], p[1]) for p in self.lvl()["visited"])

    def frontier(self, prev: dict[tuple[int, int], tuple[int, int] | None]
                 ) -> list[tuple[int, int]]:
        rows = self.rows()
        vis = self.visited()
        bad = set((p[0], p[1]) for p in self.lvl()["bad"])
        out = []
        for (x, y) in prev:
            if (x, y) in bad:
                continue
            unknown = False
            for (dx, dy) in DIRS:
                nx, ny = x + dx, y + dy
                if (0 <= nx < 80 and 0 <= ny < 21 and rows[ny][nx] == " "
                        and (nx, ny) not in vis):
                    unknown = True
                    break
            if unknown:
                out.append((x, y))
            elif rows[y][x] == "%" and (x, y) not in vis:
                out.append((x, y))
        return out

    # ------------------------------------------------------------ prompts
    def handle_need(self) -> bool:
        """Clear anything that is not the command prompt. False when stuck."""
        g = self.g
        for _ in range(20):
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
                    log_event(g, "menu cancelled: %s" % [r.text for r in g.menu_rows()][:5])
                    g.cancel()
            elif isinstance(need, YnNeed):
                p = need.prompt
                if "Do you want your possessions identified" in p or "Do you want to see" in p:
                    g.press("n")
                elif need.choices and "n" in need.choices:
                    log_event(g, "answer n: %s" % p)
                    g.press("n")
                else:
                    log_event(g, "escape: %s" % p)
                    g.cancel()
            else:
                log_event(g, "cancel need %s" % (need,))
                g.cancel()
        return g.at_command

    # ------------------------------------------------------------ actions
    def msgs_since(self, c: int) -> list[str]:
        return [m.text for m in self.g.log.since(c)]

    def farlook(self, x: int, y: int) -> str:
        c = self.g.obs.cell(x, y)
        key = (x, y, c.char, self.turn())
        if key in self.look_cache:
            return self.look_cache[key]
        r = look(self.g, x, y)
        self.handle_need()
        self.look_cache[key] = r.text
        return r.text

    def adjacent_hostiles(self) -> list[tuple[int, int, str]]:
        hero = self.g.obs.hero
        if hero is None:
            return []
        out = []
        for (dx, dy) in DIRS:
            x, y = hero[0] + dx, hero[1] + dy
            if not (0 <= x < 80 and 0 <= y < 21):
                continue
            if self.is_monster(x, y):
                t = self.farlook(x, y)
                low = t.lower()
                if any(a in low for a in AVOID_MELEE):
                    continue
                if "statue" in low:
                    continue
                if "remembered" in low:
                    recent = [m.text for m in self.g.log.last(6)]
                    if not any(m.startswith("It ") for m in recent):
                        continue
                out.append((dx, dy, t))
        return out

    def check_inventory(self) -> None:
        g = self.g
        g.press("i")
        texts: list[str] = []
        if isinstance(g.need, MenuNeed):
            texts = [("%s - " % r.letter if r.letter else "") + r.text for r in g.menu_rows()]
        elif isinstance(g.need, AckNeed):
            texts = g.text().splitlines()
        if isinstance(g.need, MenuNeed):
            g.select([])
        self.handle_need()
        self.dagger = ""
        for t in texts:
            if "dagger" in t and len(t) > 4 and t[1:4] == " - " and "weapon in" not in t:
                self.dagger = t[0]
        self.armed = any("weapon in hand" in t or "weapon in right hand" in t
                         or "weapon in hands" in t for t in texts)
        self.worn_slots = set(self.slot_of(t) for t in texts if "being worn" in t)
        self.worn_slots.discard("")
        self.inv_checked = self.turn()

    def weapon_targets(self, prev: dict[tuple[int, int], tuple[int, int] | None]
                       ) -> list[tuple[int, int]]:
        lv = self.lvl()
        done = set((p[0], p[1]) for p in lv.get("weapon_done", []))
        looked: dict[str, str] = lv.setdefault("looked", {})
        out = []
        for (x, y) in self.g.obs.find(")"):
            if (x, y) in done or (x, y) not in prev:
                continue
            k = "%d,%d" % (x, y)
            if k not in looked:
                looked[k] = look(self.g, x, y).text
                self.handle_need()
            if self.good_weapon(looked[k]) and (not self.armed or (
                    "dagger" in looked[k] and not self.dagger)):
                out.append((x, y))
        return out

    @staticmethod
    def good_weapon(t: str) -> bool:
        t = t.lower()
        if "for sale" in t:
            return False
        bad = ("arrow", "bolt", "dart", "shuriken", "boomerang", "bow", "sling",
               "crossbow", "knife", "stiletto", "whip", "pick-axe", "aklys", "club")
        if any(b in t for b in bad):
            return False
        return "weapon" in t or any(w in t for w in (
            "sword", "spear", "axe", "mace", "dagger", "hammer", "flail", "morning star",
            "trident", "lance", "scimitar", "saber", "katana", "halberd"))

    def get_weapon(self) -> None:
        g = self.g
        c = g.log.cursor
        g.press(",")
        if isinstance(g.need, MenuNeed):
            rows = [r for r in g.menu_rows() if r.selectable and self.good_weapon(r.text + " weapon")
                    and ")" not in r.text[:0]]
            rows = [r for r in rows if not any(b in r.text for b in ("arrow", "dart", "bolt"))]
            g.select(rows[:1])
        self.handle_need()
        for m in self.msgs_since(c):
            if len(m) > 4 and m[1:4] == " - " and "unpaid" not in m:
                if self.armed:
                    self.check_inventory()
                    return
                c2 = g.log.cursor
                g.press("w")
                if isinstance(g.need, YnNeed):
                    g.press(m[0])
                self.handle_need()
                log_event(g, "WIELD %s: %s" % (m, " | ".join(self.msgs_since(c2))[:200]))
                self.check_inventory()
                return

    def big_threat(self) -> tuple[int, int] | None:
        hero = self.g.obs.hero
        if hero is None:
            return None
        for y in range(max(0, hero[1] - 6), min(21, hero[1] + 7)):
            for x in range(max(0, hero[0] - 8), min(80, hero[0] + 9)):
                if self.g.obs.cell(x, y).char in "qT" and self.is_monster(x, y):
                    t = self.farlook(x, y)
                    if any(k in t for k in ("mumak", "titanothere", "baluchitherium",
                                            "troll")) and "peaceful" not in t:
                        return (x, y)
        return None

    def visible_monsters(self) -> int:
        n = 0
        for y in range(0, 21):
            for x in range(80):
                if self.is_monster(x, y):
                    n += 1
        return n

    def fight(self, dx: int, dy: int, what: str) -> None:
        c = self.g.log.cursor
        hero = self.g.obs.hero
        self.g.keys("F" + DIRS[(dx, dy)])
        self.handle_need()
        for m in self.msgs_since(c):
            if "stole" in m or "steal" in m:
                log_event(self.g, "THEFT: " + m)
                sl = self.slot_of(m)
                if sl and "stole" in m:
                    self.worn_slots.discard(sl)
            if "kill" in m or "destroy" in m:
                log_event(self.g, m + " [" + what.strip() + "]")
                if m.startswith("You kill the ") and hero is not None:
                    name = m[len("You kill the "):].rstrip("!")
                    if name in SAFE_CORPSES:
                        self.kills.append((name, self.turn(), hero[0] + dx, hero[1] + dy))

    def pray(self) -> bool:
        g = self.g
        c = g.log.cursor
        g.press("#")
        g.type("pray")
        if isinstance(g.need, YnNeed):
            g.press("y")
        self.handle_need()
        self.st["last_prayer"] = self.turn()
        log_event(g, "PRAYED: " + " | ".join(self.msgs_since(c)))
        self.save()
        return True

    def can_pray(self) -> bool:
        t = self.turn()
        last = int(self.st.get("last_prayer", -1000))
        if last < 0:
            return t > 300
        return t - last > 1300

    def eat(self) -> bool:
        g = self.g
        c = g.log.cursor
        g.press("e")
        for _ in range(3):
            need = g.need
            if isinstance(need, YnNeed) and "eat it?" in need.prompt:
                g.press("n")
                continue
            break
        need = g.need
        if isinstance(need, YnNeed) and need.letters:
            g.press(need.letters[0])
        elif isinstance(need, YnNeed) or not g.at_command:
            g.cancel()
            self.handle_need()
            log_event(g, "no food: " + " | ".join(self.msgs_since(c)))
            self.no_food = True
            return False
        self.handle_need()
        said = " | ".join(self.msgs_since(c))
        log_event(g, "ATE: " + said[:200])
        if "don't have anything" in said:
            self.no_food = True
            return False
        return True

    def eat_corpse_here(self) -> bool:
        g = self.g
        from nhsdk import here as here_
        h = here_(g)
        self.handle_need()
        if "for sale" in h.text or "zorkmid" in h.text:
            log_event(g, "not eating shop corpse")
            return False
        c = g.log.cursor
        g.press("e")
        ok = False
        if isinstance(g.need, YnNeed) and "eat it?" in g.need.prompt:
            name = g.need.prompt
            if any(("%s corpse" % k) in name for k in SAFE_CORPSES):
                g.press("y")
                ok = True
            else:
                g.press("n")
        if not ok and not g.at_command:
            g.cancel()
        self.handle_need()
        log_event(g, "CORPSE: ok=%s %s" % (ok, " | ".join(self.msgs_since(c))[:200]))
        return ok

    def elbereth(self) -> None:
        g = self.g
        c = g.log.cursor
        g.press("E")
        if isinstance(g.need, YnNeed):
            g.press("-")
        for _ in range(4):
            need = g.need
            if isinstance(need, YnNeed):
                if "add to" in need.prompt:
                    g.press("n")
                else:
                    g.press("y")
            elif isinstance(need, AckNeed):
                g.ack()
            else:
                break
        if isinstance(g.need, LineNeed):
            g.type("Elbereth")
        self.handle_need()
        log_event(g, "ELBERETH: " + " | ".join(self.msgs_since(c))[:200])

    def step(self, nxt: tuple[int, int]) -> bool:
        g = self.g
        hero = g.obs.hero
        assert hero is not None
        d = (nxt[0] - hero[0], nxt[1] - hero[1])
        c = g.log.cursor
        if self.closed_door(*nxt):
            return self.open_door(d)
        g.press(DIRS[d])
        if isinstance(g.need, YnNeed) and "Really attack" in g.need.prompt:
            g.press("n")
            self.blocked.add(nxt)
        self.handle_need()
        msgs = self.msgs_since(c)
        for m in msgs:
            if ("You see here" in m and any(f in m for f in GOOD_FOOD)
                    and "for sale" not in m and "corpse" not in m):
                self.pickup()
        if g.obs.hero == hero and not (g.last is not None and g.last.took_time):
            self.bad_edges.add((hero, nxt))
            c2 = g.obs.cell(*nxt)
            log_event(g, "edge blocked %s->%s %s %s %s" % (hero, nxt, c2.char, c2.color, msgs[-1:] if msgs else ""))
            return False
        return True

    def pickup(self) -> None:
        g = self.g
        c = g.log.cursor
        g.press(",")
        if isinstance(g.need, MenuNeed):
            rows = [r for r in g.menu_rows() if r.selectable and any(f in r.text for f in GOOD_FOOD)
                    and "corpse" not in r.text and "for sale" not in r.text]
            g.select(rows)
        self.handle_need()
        said = self.msgs_since(c)
        log_event(g, "PICKUP: " + " | ".join(said)[:200])
        for m in said:
            if "unpaid" in m and len(m) > 4 and m[1:4] == " - ":
                g.press("d")
                if isinstance(g.need, YnNeed):
                    g.press(m[0])
                self.handle_need()
                log_event(g, "dropped unpaid " + m)
        self.no_food = False

    def open_door(self, d: tuple[int, int]) -> bool:
        g = self.g
        hero = g.obs.hero
        assert hero is not None
        target = (hero[0] + d[0], hero[1] + d[1])
        if d[0] != 0 and d[1] != 0:
            self.blocked.add(target)
            return False
        lv = self.lvl()
        key = "%d,%d" % target
        kicks = lv.setdefault("kicks", {})
        c = g.log.cursor
        g.press("o")
        if isinstance(g.need, KeyNeed) and g.need.kind == "direction":
            g.press(DIRS[d])
        self.handle_need()
        msgs = " ".join(self.msgs_since(c))
        if "no door" in msgs or "broken" in msgs:
            lv["bad"].append(list(target))
            return False
        if "locked" in msgs:
            n = kicks.get(key, 0)
            if n >= 40:
                lv["bad"].append(list(target))
                return False
            kicks[key] = n + 1
            c = g.log.cursor
            g.press("^D")
            if isinstance(g.need, KeyNeed) and g.need.kind == "direction":
                g.press(DIRS[d])
            self.handle_need()
            log_event(g, "kick: " + " ".join(self.msgs_since(c)))
        return True

    def food_targets(self, prev: dict[tuple[int, int], tuple[int, int] | None]
                     ) -> list[tuple[int, int]]:
        lv = self.lvl()
        done = set((p[0], p[1]) for p in lv.get("food_done", []))
        looked: dict[str, str] = lv.setdefault("looked", {})
        out = []
        for (x, y) in self.g.obs.find("%"):
            if (x, y) in done or (x, y) not in prev:
                continue
            k = "%d,%d" % (x, y)
            if k not in looked:
                looked[k] = look(self.g, x, y).text
                self.handle_need()
            t = looked[k]
            if ("corpse" not in t and "for sale" not in t
                    and any(f in t for f in GOOD_FOOD)):
                out.append((x, y))
        return out

    def armor_targets(self, prev: dict[tuple[int, int], tuple[int, int] | None]
                      ) -> list[tuple[int, int]]:
        lv = self.lvl()
        done = set((p[0], p[1]) for p in lv.get("armor_done", []))
        looked: dict[str, str] = lv.setdefault("looked", {})
        out = []
        for (x, y) in self.g.obs.find("["):
            if (x, y) in done or (x, y) not in prev:
                continue
            k = "%d,%d" % (x, y)
            if k not in looked:
                looked[k] = look(self.g, x, y).text
                self.handle_need()
            t = looked[k]
            if "for sale" in t:
                continue
            if self.slot_of(t) and self.slot_of(t) not in self.worn_slots:
                out.append((x, y))
        return out

    @staticmethod
    def slot_of(t: str) -> str:
        t = t.lower()
        for key, slot in (("shield", "shield"), ("helm", "helm"), ("hat", "helm"),
                          ("cap", "helm"), ("boots", "boots"), ("shoes", "boots"),
                          ("gloves", "gloves"), ("gauntlets", "gloves"),
                          ("cloak", "cloak"), ("robe", "cloak"),
                          ("mail", "body"), ("armor", "body"), ("jacket", "body")):
            if key in t:
                return slot
        return ""

    def get_armor(self) -> None:
        g = self.g
        c = g.log.cursor
        g.press(",")
        if isinstance(g.need, MenuNeed):
            rows = [r for r in g.menu_rows() if r.selectable and self.slot_of(r.text)
                    and self.slot_of(r.text) not in self.worn_slots
                    and "for sale" not in r.text]
            g.select(rows[:1])
        self.handle_need()
        said = self.msgs_since(c)
        for m in said:
            if len(m) > 4 and m[1:4] == " - " and self.slot_of(m):
                if "unpaid" in m:
                    g.press("d")
                    if isinstance(g.need, YnNeed):
                        g.press(m[0])
                    self.handle_need()
                    continue
                c2 = g.log.cursor
                g.press("W")
                if isinstance(g.need, YnNeed):
                    g.press(m[0])
                self.handle_need()
                w = " | ".join(self.msgs_since(c2))
                log_event(g, "WEAR %s: %s" % (m, w[:200]))
                if "You are" in w and "wearing" in w or "cannot" in w or "can't" in w:
                    g.press("d")
                    if isinstance(g.need, YnNeed):
                        g.press(m[0])
                    self.handle_need()
                else:
                    self.worn_slots.add(self.slot_of(m))

    def rest(self, n: int) -> None:
        self.g.count("s", n)
        self.handle_need()

    def where_am_i(self) -> str:
        g = self.g
        g.press("#")
        g.type("overview")
        section = ""
        found = ""
        for _ in range(5):
            if isinstance(g.need, MenuNeed):
                for r in g.menu_rows():
                    t = r.text
                    if t and not t.startswith(" "):
                        section = t.rstrip(":")
                    if "You are here" in t:
                        found = section
                g.select([])
            elif isinstance(g.need, AckNeed):
                for line in g.text().splitlines():
                    if line and not line.startswith(" "):
                        section = line.strip().rstrip(":")
                    if "You are here" in line:
                        found = section
                g.ack()
            else:
                break
        self.handle_need()
        return found

    def known_downs(self) -> list[tuple[int, int]]:
        lv = self.lvl()
        downs = set((p[0], p[1]) for p in lv.get("downs", []))
        for p in self.g.obs.find(">"):
            downs.add(p)
        lv["downs"] = [list(p) for p in downs]
        avoid = set((p[0], p[1]) for p in lv.get("avoid_down", []))
        return [p for p in downs if p not in avoid]

    def descend(self) -> bool:
        g = self.g
        downs = self.known_downs()
        if not downs:
            return False
        tgt = downs[0]
        if g.obs.hero != tgt:
            prev = self.bfs()
            if tgt in prev:
                nxt = self.first_step(prev, tgt)
                if nxt is not None:
                    self.step(nxt)
                return False
            r = travel(g, *tgt)
            self.handle_need()
            if g.obs.hero != tgt:
                if r.reason == "no_progress":
                    self.travel_fail += 1
                    if self.travel_fail > 20:
                        self.travel_fail = 0
                return False
        d0 = g.obs.stats.depth
        g.press(">")
        self.handle_need()
        if g.obs.stats.depth == d0:
            return False
        self.blocked = set()
        self.bad_edges = set()
        self.item_target = None
        where = self.where_am_i()
        log_event(g, "DESCENDED to %s (%s)" % (g.obs.stats.depth, where))
        if "Mines" in where:
            g.press("<")
            self.handle_need()
            if g.obs.stats.depth == d0:
                self.lvl().setdefault("avoid_down", []).append(list(tgt))
                log_event(g, "came back up from the Mines; avoiding %s" % (tgt,))
                self.save()
                return False
        self.st["max_depth"] = max(int(self.st["max_depth"]), g.obs.stats.depth or 0)
        self.save()
        return True

    def search_spot(self, prev: dict[tuple[int, int], tuple[int, int] | None]
                    ) -> tuple[int, int] | None:
        rows = self.rows()
        lv = self.lvl()
        searched: dict[str, int] = lv["searched"]
        hero = self.g.obs.hero
        best = None
        bestscore = -1e9
        for (x, y) in prev:
            ch = rows[y][x]
            if ch not in ".#":
                continue
            blanks = 0
            walls = 0
            for (dx, dy) in DIRS:
                nx, ny = x + dx, y + dy
                if not (0 <= nx < 80 and 0 <= ny < 21):
                    continue
                if rows[ny][nx] == " ":
                    blanks += 1
                if rows[ny][nx] in "|-":
                    walls += 1
            if blanks == 0 and walls == 0:
                continue
            npass = len(self.neighbors(x, y))
            s = searched.get("%d,%d" % (x, y), 0)
            if s >= 30:
                continue
            score = blanks * 2 + walls + (6 if ch == "#" and npass <= 1 else 0) - s / 5.0
            dist = abs(x - hero[0]) + abs(y - hero[1]) if hero else 0
            score -= dist / 15.0
            if score > bestscore:
                bestscore = score
                best = (x, y)
        return best

    # ------------------------------------------------------------ main
    def tick(self) -> str:
        """One decision. Returns a short tag."""
        g = self.g
        if not self.handle_need():
            return "stuck-prompt"
        s = g.obs.stats
        hp, hpmax = s.hp or 0, s.hp_max or 1
        self.mark_visited()
        if self.turn() - self.inv_checked > 300 or any(
                "stole" in m.text for m in g.log.last(3)):
            self.check_inventory()
        hostiles = self.adjacent_hostiles()
        low = hp < hpmax / 7 or hp < 6
        if low and self.can_pray():
            self.pray()
            return "pray"
        hero_now = g.obs.hero
        on_elb = hero_now is not None and self.elb == hero_now
        if not on_elb:
            self.elb = None
        if on_elb and hp < hpmax * 0.6 and hp >= self.elb_hp - max(4, hpmax // 8) and hp > 5:
            self.elb_hp = max(self.elb_hp, hp)
            g.keys("ms")
            self.handle_need()
            return "elbrest"
        lt = self.turn() - int(self.lvl()["arrived"])
        if hero_now is not None and (self.dagger or (lt > 1500 and self.visible_monsters() <= 2)):
            for (dx, dy) in DIRS:
                ex, ey = hero_now[0] + dx, hero_now[1] + dy
                if (0 <= ex < 80 and 0 <= ey < 21 and g.obs.cell(ex, ey).char == "e"
                        and "floating eye" in self.farlook(ex, ey)):
                    c = g.log.cursor
                    if not self.dagger:
                        g.keys("F" + DIRS[(dx, dy)])
                        self.handle_need()
                        log_event(g, "MELEE floating eye: " + " | ".join(self.msgs_since(c)))
                        return "eye-melee"
                    g.press("t")
                    if isinstance(g.need, YnNeed):
                        g.press(self.dagger)
                    if isinstance(g.need, KeyNeed) and g.need.kind == "direction":
                        g.press(DIRS[(dx, dy)])
                    self.handle_need()
                    log_event(g, "THROW at floating eye: " + " | ".join(self.msgs_since(c)))
                    self.check_inventory()
                    return "throw"
        threat = self.big_threat()
        if threat is not None and hero_now is not None:
            pv = self.bfs()
            best = None
            bd = max(abs(hero_now[0] - threat[0]), abs(hero_now[1] - threat[1]))
            for nb in self.neighbors(*hero_now):
                if nb not in pv or self.is_monster(*nb):
                    continue
                d = max(abs(nb[0] - threat[0]), abs(nb[1] - threat[1]))
                if d > bd:
                    bd, best = d, nb
            if best is not None:
                log_event(g, "FLEE from %s to %s" % (threat, best))
                if self.step(best):
                    return "flee"
        if hostiles:
            if (hp < hpmax / 3 and not self.can_pray()
                    and (not on_elb or self.turn() - self.elb_turn > 2)):
                self.elb_turn = self.turn()
                self.elb = hero_now
                self.elb_hp = hp
                self.elbereth()
                return "elbereth"
            dx, dy, t = hostiles[0]
            self.fight(dx, dy, t)
            return "fight"
        if s.hunger in ("Weak", "Fainting") and (self.can_pray() or (
                s.hunger == "Fainting"
                and self.turn() - int(self.st.get("last_prayer", -1000)) > 800)):
            self.pray()
            return "pray"
        if s.hunger != "Satiated" and self.kills:
            hero0 = g.obs.hero
            fresh = [k for k in self.kills if self.turn() - k[1] < 40]
            self.kills = fresh
            if fresh and hero0 is not None:
                k = fresh[-1]
                if (k[2], k[3]) == hero0:
                    self.kills = []
                    if self.eat_corpse_here():
                        return "eatcorpse"
                else:
                    pv = self.bfs()
                    nx = self.first_step(pv, (k[2], k[3])) if (k[2], k[3]) in pv else None
                    if nx is not None and self.step(nx):
                        return "tocorpse"
                    self.kills = []
        if s.hunger in ("Hungry", "Weak", "Fainting") and not self.no_food:
            if self.eat():
                return "eat"
        if hp < hpmax * 0.5 and self.visible_monsters() == 0:
            if not on_elb:
                self.elb = hero_now
                self.elb_hp = hp
                self.elb_turn = self.turn()
                self.elbereth()
                return "elbereth-rest"
            self.rest(20)
            return "rest"
        prev = self.bfs()
        lv = self.lvl()
        level_turns = self.turn() - int(lv["arrived"])
        downs = self.known_downs()
        front = self.frontier(prev)
        xl = s.xl or 1
        depth = s.depth or 1
        ac = s.ac if s.ac is not None else 10
        deep_ok = depth < xl + (2 if ac <= 3 else 1) or level_turns > 2000
        want_descend = bool(downs) and deep_ok and (not front or level_turns > 900)
        if want_descend and hp >= hpmax * 0.8:
            if self.descend():
                return "descend"
            if not g.at_command:
                self.handle_need()
            hero1 = g.obs.hero
            pv = self.bfs()
            for dn in downs:
                if dn in pv and hero1 != dn:
                    nx = self.first_step(pv, dn)
                    if nx is not None and self.step(nx):
                        return "todown"
        elif want_descend:
            if self.visible_monsters() == 0:
                self.rest(20)
                return "rest"
        # closed doors adjacent orthogonally to a reachable cell
        hero = g.obs.hero
        assert hero is not None
        bad = set((p[0], p[1]) for p in lv["bad"])
        for (dx, dy) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            dt = (hero[0] + dx, hero[1] + dy)
            if self.closed_door(*dt) and dt not in bad:
                self.open_door((dx, dy))
                return "door"
        door_targets = []
        for (x, y) in prev:
            for (dx, dy) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                dt = (x + dx, y + dy)
                if self.closed_door(*dt) and dt not in bad:
                    door_targets.append((x, y))
        it = self.item_target
        if it is not None and (it[0], it[1]) not in prev and (it[0], it[1]) != hero:
            it = None
        if it is None:
            for kind, lst in (("food", self.food_targets(prev)),
                              ("weapon", self.weapon_targets(prev)),
                              ("armor", self.armor_targets(prev))):
                if lst:
                    it = (lst[0][0], lst[0][1], kind)
                    break
        self.item_target = it
        if it is not None:
            pos = (it[0], it[1])
            if pos == hero:
                lv.setdefault(it[2] + "_done", []).append(list(pos))
                self.item_target = None
                if it[2] == "food":
                    self.pickup()
                elif it[2] == "weapon":
                    self.get_weapon()
                else:
                    self.get_armor()
                return "item-" + it[2]
            nxt = self.first_step(prev, pos)
            if nxt is not None and self.step(nxt):
                return "to-" + it[2]
            lv.setdefault(it[2] + "_done", []).append(list(pos))
            self.item_target = None
        targets = front + door_targets
        if targets:
            def dist(p: tuple[int, int]) -> int:
                n = 0
                cur: tuple[int, int] | None = p
                while cur is not None and cur != hero:
                    cur = prev.get(cur)
                    n += 1
                return n
            tgt = min(targets, key=dist)
            nxt = self.first_step(prev, tgt)
            if nxt is None:
                lv["bad"].append(list(tgt))
                return "badtarget"
            if not self.step(nxt):
                self.stuck += 1
                if self.stuck > 5:
                    lv["bad"].append(list(tgt))
                    self.stuck = 0
                return "blocked"
            self.stuck = 0
            return "explore"
        if downs and deep_ok and self.descend():
            return "descend"
        st = lv.get("spot")
        spot: tuple[int, int] | None = (st[0], st[1]) if st else None
        if spot is None or spot not in prev:
            spot = self.search_spot(prev)
            lv["spot"] = list(spot) if spot else None
        if spot is None:
            lv["searched"] = {}
            self.rest(10)
            return "nothing"
        if hero == spot:
            self.rest(10)
            key = "%d,%d" % spot
            lv["searched"][key] = lv["searched"].get(key, 0) + 10
            if lv["searched"][key] >= 30:
                lv["spot"] = None
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    k2 = "%d,%d" % (spot[0] + dx, spot[1] + dy)
                    lv["searched"][k2] = lv["searched"].get(k2, 0) + 5
            return "search"
        nxt = self.first_step(prev, spot)
        if nxt is None or not self.step(nxt):
            lv["searched"]["%d,%d" % spot] = 99
            lv["spot"] = None
            return "blocked"
        return "tosearch"


def main(game: Game) -> None:  # noqa
    budget_file = HERE / "budget.txt"
    budget = int(budget_file.read_text().strip()) if budget_file.exists() else 1500
    a = Agent(game)
    settle(game)
    game.press("i")
    if isinstance(game.need, MenuNeed):
        print("INVENTORY:", [r.text for r in game.menu_rows()])
    elif isinstance(game.need, AckNeed):
        print("INVENTORY:", game.text())
    a.handle_need()
    start = a.turn()
    counts: dict[str, int] = {}
    try:
        for i in range(20000):
            tag = a.tick()
            counts[tag] = counts.get(tag, 0) + 1
            if i % 50 == 0:
                a.save()
            if a.turn() - start > budget:
                break
            if tag == "stuck-prompt":
                break
            s = game.obs.stats
            if (s.hp or 0) < (s.hp_max or 1) / 4 and not a.can_pray() and a.adjacent_hostiles():
                log_event(game, "DANGER: low hp, no prayer")
    except GameOver as e:
        print("GAME OVER", e, game.ending)
    finally:
        a.st["worn"] = sorted(a.worn_slots)
        a.save()
        with (HERE / "msgs.log").open("a") as f:
            for m in game.log.since(0):
                f.write("%s %s\n" % (m.turn, m.text))
            f.write("---- end of run\n")
        print(counts)
        if not game.closed and game.at_command:
            pv = a.bfs()
            lv = a.lvl()
            print("frontier", a.frontier(pv)[:20], "bad", lv["bad"][:20],
                  "spot", lv.get("spot"), "reach", len(pv),
                  "level_turns", a.turn() - int(lv["arrived"]))
        for m in game.log.last(25):
            print("  ", m.turn, m.text)
        if not game.closed:
            print(game.screen())
        else:
            print("ENDING:", game.ending)
