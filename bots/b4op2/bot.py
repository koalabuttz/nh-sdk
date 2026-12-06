"""b4op2 autonomous explorer: explore, fight, eat, pray, descend.

Run: nhsdk run b4op2 bots/b4op2/bot.py
Tunables via env: B4_TURNS (turn budget for this run), B4_ACTIONS.
"""
from __future__ import annotations

import json
import os
from collections import deque
from pathlib import Path
from typing import Any

from nhsdk import (AckNeed, Fact, Game, GameOver, KeyNeed, LineNeed, MenuNeed,
                   PositionNeed, YnNeed, look, settle, travel, travel_to)

STATE = Path(__file__).with_name("state.json")

DIRS: dict[tuple[int, int], str] = {
    (-1, 0): "h", (1, 0): "l", (0, -1): "k", (0, 1): "j",
    (-1, -1): "y", (1, -1): "u", (-1, 1): "b", (1, 1): "n",
}
MON_EXTRA = set("@&':;")
ITEM_CHARS = set(")[%?/=!(\"*$")
FLOORISH = set(".#<>{_`") | ITEM_CHARS
NEVER_MELEE = ("floating eye", "gas spore")
SAFE_CORPSES = ("floating eye", "newt", "jackal", "sewer rat", "grid bug",
                "gnome", "gnome lord", "dwarf", "hill orc", "Mordor orc",
                "Uruk-hai", "hobgoblin", "coyote", "fox", "goblin", "hobbit",
                "lichen", "giant rat", "gecko", "iguana", "cave spider",
                "gnome king", "dwarf lord", "rothe", "giant beetle",
                "jaguar", "lynx", "wolf", "warg", "winter wolf cub", "pony",
                "rock piercer", "giant ant", "soldier ant", "fire ant", "ape", "monkey",
                "dingo", "giant spider", "owlbear", "yeti", "leocrotta",
                "gnome lord", "hill giant", "wererat")[:-1]

WANT = ("long sword", "dagger", "spear", "food ration", "lembas", "cram ration",
        "apple", "carrot", "fortune cookie", "lichen corpse", "orange",
        "banana", "melon", "pancake", "cream pie", "candy bar", "K-ration",
        "C-ration", "elven dagger", "potion", "scroll", "orcish helm",
        "dwarvish iron helm", "hard hat", "helmet", "leather armor", "ring mail",
        "scale mail", "chain mail", "splint mail", "banded mail", "mithril",
        "studded leather armor")
WEAPON_PREF = ("long sword", "dwarvish mattock", "battle-axe", "broadsword",
               "silver spear", "dwarvish spear", "spear", "axe", "elven dagger",
               "dagger")

Pos = tuple[int, int]


LOGF = Path(__file__).with_name("runlog.txt")


def log(*a: object) -> None:
    line = " ".join(str(x) for x in a)
    print(line, flush=True)
    with LOGF.open("a") as f:
        f.write(line + "\n")


class Bot:
    def __init__(self, game: Game) -> None:
        self.g = game
        self.st: dict[str, Any] = {}
        if STATE.exists():
            self.st = json.loads(STATE.read_text())
        if self.st.get("character") != game.character:
            self.st = {"character": game.character, "last_prayer": -10000,
                       "levels": {}, "branch": "Dungeons", "mines_stairs": {},
                       "prayers": 0}
        self.turn_budget = int(os.environ.get("B4_TURNS", "1500"))
        self.action_budget = int(os.environ.get("B4_ACTIONS", "20000"))
        self.peace_cache: dict[tuple[Pos, int], str] = {}
        self.events: list[str] = []
        self.fail_edges: dict[tuple[Pos, Pos], int] = {}
        self.cur_depth = -1
        self.stuck = 0
        self.last_kill_turn = -100
        self.mem: dict[Pos, str] = {}
        self.kill: tuple[Pos, str, int] | None = None
        self.elb: Pos | None = None
        self.stairs_block: dict[Pos, int] = {}
        self.stair_fail = 0
        self.elb_losses = 0
        self.eye_throws = 0
        self.progress_turn = 0
        self.ms_logged = False
        self.last_elb_turn = -100

    # ------------------------------------------------------------ state
    def save(self) -> None:
        STATE.write_text(json.dumps(self.st))

    @property
    def turn(self) -> int:
        return self.g.obs.stats.time or 0

    def lvkey(self) -> str:
        return "%s:%s" % (self.st.get("branch", "Dungeons"), self.g.obs.stats.depth)

    def lv(self) -> dict[str, Any]:
        k = self.lvkey()
        levels: dict[str, Any] = self.st["levels"]
        if k not in levels:
            levels[k] = {"visited": [], "searched": {}, "arrived": self.turn,
                         "kicks": {}}
        d: dict[str, Any] = levels[k]
        return d

    def ev(self, s: str) -> None:
        line = "T%d D%s HP%s/%s: %s" % (self.turn, self.g.obs.stats.depth,
                                        self.g.obs.stats.hp,
                                        self.g.obs.stats.hp_max, s)
        log(line)

    # ------------------------------------------------------------ prompts
    def unblock(self) -> bool:
        """Get back to the command prompt. False if the game is over."""
        for _ in range(20):
            if self.g.closed or self.g.need is None:
                return False
            r = settle(self.g)
            if r.reason == "closed":
                return False
            if self.g.at_command:
                return True
            need = self.g.need
            if isinstance(need, YnNeed):
                p = need.prompt
                self.ev("prompt: %s" % p)
                if "Really attack" in p:
                    self.g.press("n")
                elif "possessions identified" in p or p.startswith("Do you want"):
                    self.g.press("n")
                else:
                    self.g.cancel()
            elif isinstance(need, MenuNeed):
                self.g.cancel()
            else:
                self.g.cancel()
        return self.g.at_command

    # ------------------------------------------------------------ map
    def rows(self) -> list[str]:
        return self.g.obs.rows()

    def is_door(self, x: int, y: int) -> bool:
        c = self.g.obs.cell(x, y)
        return c.char in "|-" and c.color in ("brown", "yellow")

    def is_closed_door(self, x: int, y: int) -> bool:
        c = self.g.obs.cell(x, y)
        return c.char == "+" and c.color in ("brown", "yellow")

    def is_monster(self, x: int, y: int) -> bool:
        c = self.g.obs.cell(x, y)
        f = self.g.obs.fact(x, y)
        if f & (Fact.HERO | Fact.STATUE):
            return False
        return c.char.isalpha() or c.char in MON_EXTRA

    def passable(self, x: int, y: int) -> bool:
        c = self.g.obs.cell(x, y)
        ch = c.char
        if self.g.obs.fact(x, y) & Fact.HERO:
            return True
        if ch == "#":
            return c.color not in ("green", "cyan")  # tree, iron bars
        if ch in FLOORISH:
            return True
        if self.is_door(x, y):
            return True
        if self.g.obs.fact(x, y) & Fact.PET:
            return True
        return False

    def in_map(self, x: int, y: int) -> bool:
        return 0 <= x < 80 and 1 <= y < 21

    def can_step(self, a: Pos, b: Pos) -> bool:
        dx, dy = b[0] - a[0], b[1] - a[1]
        if dx and dy:
            if self.is_door(*a) or self.is_door(*b) or self.is_closed_door(*b):
                return False
        if self.fail_edges.get((a, b), 0) >= 2:
            return False
        return True

    def near_visited(self) -> set[Pos]:
        out: set[Pos] = set()
        for x, y in self.lv()["visited"]:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    out.add((x + dx, y + dy))
        return out

    def mark_visited(self) -> None:
        h = self.g.obs.hero
        if h is None:
            return
        v = self.lv()["visited"]
        if [h[0], h[1]] not in v:
            v.append([h[0], h[1]])
            self.progress_turn = self.turn

    def blocked_by_monster(self, x: int, y: int) -> bool:
        if self.g.obs.fact(x, y) & Fact.PET:
            return False
        return self.is_monster(x, y)

    def bfs(self, goal: Any, avoid_traps: bool = True) -> list[Pos] | None:
        """Path from hero to the nearest cell where goal(x,y) is True."""
        h = self.g.obs.hero
        if h is None:
            return None
        prev: dict[Pos, Pos | None] = {h: None}
        q: deque[Pos] = deque([h])
        while q:
            p = q.popleft()
            if p != h and goal(*p):
                path = [p]
                while prev[path[-1]] is not None and prev[path[-1]] != h:
                    pp = prev[path[-1]]
                    assert pp is not None
                    path.append(pp)
                return list(reversed(path))
            for (dx, dy) in DIRS:
                n = (p[0] + dx, p[1] + dy)
                if n in prev or not self.in_map(*n):
                    continue
                ch = self.g.obs.cell(*n).char
                closed = self.is_closed_door(*n)
                if not (self.passable(*n) or closed or (ch == "^" and not avoid_traps)):
                    if not goal(*n):
                        continue
                    if not self.blocked_by_monster(*n) and not closed:
                        continue
                if self.blocked_by_monster(*n) and not goal(*n):
                    continue
                if not self.can_step(p, n):
                    continue
                prev[n] = p
                if closed and not goal(*n):
                    # can enter a door only after opening; still allow path through
                    pass
                q.append(n)
        return None

    # ------------------------------------------------------------ actions
    def step(self, to: Pos) -> bool:
        h = self.g.obs.hero
        assert h is not None
        d = (to[0] - h[0], to[1] - h[1])
        key = DIRS[d]
        if self.is_closed_door(*to):
            return self.open_door(to, key)
        m = self.g.mark()
        self.g.press(key)
        if isinstance(self.g.need, YnNeed) and ("hole" in self.g.need.prompt
                                                 or "trap door" in self.g.need.prompt) \
                and self.descend_ready():
            self.ev("taking the %s" % self.g.need.prompt)
            self.g.press("y")
        if isinstance(self.g.need, YnNeed):
            self.ev("step prompt: %s" % self.g.need.prompt)
            self.g.press("n") if self.g.need.choices and "n" in self.g.need.choices else self.g.cancel()
            self.fail_edges[(h, to)] = self.fail_edges.get((h, to), 0) + 2
        self.unblock()
        out = self.g.since(m)
        if not out.moved and not out.took_time:
            self.fail_edges[(h, to)] = self.fail_edges.get((h, to), 0) + 1
            txt = out.text
            if txt:
                self.ev("step %s failed: %s" % (key, txt[:80]))
            return False
        self.mark_visited()
        txt = out.text
        if "feverish" in txt:
            self.st["lycanthropy"] = True
        if "You see here" in txt or "several objects" in txt or "Things that are here" in txt \
                or "many objects" in txt:
            self.maybe_pickup(txt)
        return True

    def maybe_pickup(self, txt: str) -> None:
        low = txt.lower()
        if "You see here" in txt and not any(w in low for w in WANT):
            return
        if "corpse" in low and "lichen corpse" not in low and "several" not in low \
                and "many" not in low and "Things" not in txt:
            return
        m = self.g.mark()
        self.g.press(",")
        need = self.g.need
        if isinstance(need, MenuNeed):
            rows = [r for r in self.g.menu_rows()
                    if r.selectable and any(w in r.text.lower() for w in WANT)
                    and ("corpse" not in r.text or "lichen" in r.text)]
            self.g.select(rows)
        elif isinstance(need, YnNeed):
            self.g.cancel()
        self.unblock()
        got = self.g.since(m).text
        if got:
            self.ev("pickup: %s" % got.replace("\n", " / ")[:150])
        self.st["no_food"] = False
        self.refresh_gear()

    def wear_all(self, inv: list[str]) -> None:
        section = ""
        for ln in inv:
            if " - " not in ln:
                section = ln.strip()
                continue
            if section != "Armor" or "(being worn)" in ln:
                continue
            letter = ln.split(" - ")[0].strip()[-1]
            if self.st.setdefault("wear_tried", {}).get(ln):
                continue
            self.st["wear_tried"][ln] = 1
            m = self.g.mark()
            self.g.press("W")
            if isinstance(self.g.need, YnNeed) and self.g.need.letters is not None \
                    and letter in self.g.need.letters:
                self.g.press(letter)
            elif not self.g.at_command:
                self.g.cancel()
            self.unblock()
            self.ev("wear %s: %s" % (ln.strip(), self.g.since(m).text[:100]))

    def throw_at(self, p: Pos) -> bool:
        h = self.g.obs.hero
        assert h is not None
        d = (p[0] - h[0], p[1] - h[1])
        if d not in DIRS:
            return False
        inv = self.inventory()
        cand = [ln for ln in inv if " - " in ln and "dagger" in ln and "(weapon in" not in ln]
        if not cand and not self.hp_low(0.8) and self.visible_hostile_count() <= 1 \
                and self.turn - self.progress_turn > 300:
            cand = [ln for ln in inv if " - " in ln and "(weapon in" in ln]
            if cand:
                self.st["thrown_weapon"] = [p[0], p[1], self.lvkey()]
        if not cand:
            return False
        letter = cand[0].split(" - ")[0].strip()[-1]
        m = self.g.mark()
        self.g.press("t")
        if isinstance(self.g.need, YnNeed):
            self.g.press(letter)
        if isinstance(self.g.need, YnNeed) and self.g.need.letters is None:
            self.g.press("y")
        if isinstance(self.g.need, KeyNeed) and self.g.need.kind == "direction":
            self.g.press(DIRS[d])
        self.unblock()
        self.ev("throw: %s" % self.g.since(m).text.replace("\n", " / ")[:120])
        return True

    def quaff_unknown(self) -> bool:
        inv = self.inventory()
        pots = [ln for ln in inv if " - " in ln and "potion" in ln]
        if not pots:
            return False
        letter = pots[0].split(" - ")[0].strip()[-1]
        m = self.g.mark()
        self.g.press("q")
        if isinstance(self.g.need, YnNeed) and self.g.need.letters is None:
            self.g.press("n")  # do not drink from a fountain
        if isinstance(self.g.need, YnNeed):
            self.g.press(letter)
        self.unblock()
        self.ev("QUAFF %s: %s" % (pots[0].strip(), self.g.since(m).text.replace("\n", " / ")[:150]))
        return True

    def refresh_gear(self) -> None:
        inv = self.inventory()
        self.wear_all(inv)
        wielded = [ln for ln in inv if "(weapon in" in ln]
        for name in WEAPON_PREF:
            if wielded and name in wielded[0]:
                return
            cand = [ln for ln in inv if " - " in ln and name in ln and "corpse" not in ln]
            if cand:
                letter = cand[0].split(" - ")[0].strip()[-1]
                m = self.g.mark()
                self.g.press("w")
                if isinstance(self.g.need, YnNeed):
                    self.g.press(letter)
                self.unblock()
                self.ev("wield: %s" % self.g.since(m).text[:100])
                return

    def open_door(self, to: Pos, key: str) -> bool:
        lv = self.lv()
        kk = "%d,%d" % to
        kicks = lv["kicks"].get(kk, 0)
        m = self.g.mark()
        self.g.press("o")
        if isinstance(self.g.need, KeyNeed) and self.g.need.kind == "direction":
            self.g.press(key)
        self.unblock()
        txt = self.g.since(m).text
        if "locked" in txt:
            if kicks >= 12:
                h = self.g.obs.hero
                assert h is not None
                self.fail_edges[(h, to)] = 5
                return False
            lv["kicks"][kk] = kicks + 1
            m = self.g.mark()
            self.g.press("^D")
            if isinstance(self.g.need, KeyNeed) and self.g.need.kind == "direction":
                self.g.press(key)
            self.unblock()
            self.ev("kick door: %s" % self.g.since(m).text[:80])
        elif "stuck" in txt or "opens" in txt or "The door" in txt:
            pass
        else:
            h = self.g.obs.hero
            assert h is not None
            self.fail_edges[(h, to)] = self.fail_edges.get((h, to), 0) + 1
            if txt:
                self.ev("open: %s" % txt[:80])
        return True

    def farlook(self, p: Pos) -> str:
        k = (p, self.turn)
        if k in self.peace_cache:
            return self.peace_cache[k]
        r = look(self.g, p[0], p[1])
        self.unblock()
        t = r.text
        self.peace_cache[k] = t
        return t

    def adjacent_hostiles(self) -> list[tuple[Pos, str]]:
        h = self.g.obs.hero
        if h is None:
            return []
        out: list[tuple[Pos, str]] = []
        for (dx, dy) in DIRS:
            p = (h[0] + dx, h[1] + dy)
            if not self.in_map(*p):
                continue
            if not self.is_monster(*p):
                continue
            if self.g.obs.fact(*p) & Fact.PET:
                continue
            t = self.farlook(p)
            if "peaceful" in t or "tame" in t:
                continue
            out.append((p, t))
        return out

    def attack(self, p: Pos, desc: str) -> None:
        h = self.g.obs.hero
        assert h is not None
        key = DIRS[(p[0] - h[0], p[1] - h[1])]
        if self.is_door(*h) or self.is_door(*p):
            if key in "yubn":
                # cannot attack diagonally through doorway? you can attack; fine
                pass
        m = self.g.mark()
        self.g.keys("F" + key)
        self.unblock()
        txt = self.g.since(m).text
        if "bare hands" in txt or "stole" in txt or "steals" in txt:
            self.refresh_gear()
        if "feverish" in txt:
            self.st["lycanthropy"] = True
            self.ev("LYCANTHROPY")
        if "You kill" in txt or "You destroy" in txt:
            self.last_kill_turn = self.turn
            name = desc.split("\n")[0]
            if "(" in name and name.endswith(")"):
                name = name[name.rindex("(") + 1:-1]
            name = name.replace("peaceful ", "")
            self.kill = (p, name, self.turn)
            self.ev("killed: %s" % desc.split("\n")[0][:60])

    def pray(self) -> str:
        m = self.g.mark()
        self.g.press("#")
        self.g.type("pray")
        if isinstance(self.g.need, YnNeed):
            self.g.press("y")
        self.unblock()
        self.st["last_prayer"] = self.turn
        self.st["prayers"] = self.st.get("prayers", 0) + 1
        self.save()
        t = self.g.since(m).text
        self.ev("PRAYED: %s" % t.replace("\n", " / ")[:200])
        return t

    def can_pray(self, gap: int = 1000) -> bool:
        last = int(self.st.get("last_prayer", -10000))
        if last < 0:
            return self.turn >= 120
        return self.turn - last >= gap

    def inventory(self) -> list[str]:
        self.g.press("i")
        lines: list[str] = []
        if isinstance(self.g.need, (MenuNeed, AckNeed)):
            lines = self.g.text().split("\n")
        self.unblock()
        return lines

    def eat(self, corpse_only: bool = False) -> bool:
        m = self.g.mark()
        self.g.press("e")
        for _ in range(3):
            need = self.g.need
            if isinstance(need, YnNeed) and "here; eat it?" in need.prompt \
                    and "corpse" not in need.prompt and "glob" not in need.prompt:
                self.g.press("y")
                continue
            if isinstance(need, YnNeed) and "corpse" in need.prompt and need.letters is None:
                name = need.prompt.split("There is ")[-1].split(" corpse")[0]
                name = name.replace("a ", "", 1).replace("an ", "", 1).strip()
                fresh = self.kill is not None and self.turn - self.kill[2] < 40 \
                    and self.kill[1] == name and "There is " in need.prompt
                if fresh and name in SAFE_CORPSES:
                    self.g.press("y")
                else:
                    self.g.press("n")
                continue
            if isinstance(need, YnNeed) and need.letters is not None:
                letters = need.letters
                if letters and not corpse_only:
                    self.g.press(letters[0])
                else:
                    self.g.cancel()
                break
            break
        for _ in range(10):
            need = self.g.need
            if isinstance(need, YnNeed) and "Stop eating" in need.prompt:
                self.g.press("y")
            elif isinstance(need, YnNeed) and "Continue eating" in need.prompt:
                self.g.press("y")
            elif isinstance(need, AckNeed):
                self.g.ack()
            else:
                break
        self.unblock()
        t = self.g.since(m).text
        self.ev("eat: %s" % t.replace("\n", " / ")[:150])
        return not ("You don't have anything" in t and "to eat" in t)

    def try_eat_corpse_here(self) -> None:
        # only if hungry and corpse fresh, handled via eat()
        pass

    def elbereth(self) -> None:
        m = self.g.mark()
        self.g.press("E")
        for _ in range(6):
            need = self.g.need
            if isinstance(need, YnNeed):
                if need.letters is not None:
                    self.g.press("-")
                elif "add to the current engraving" in need.prompt:
                    self.g.press("n")
                else:
                    self.g.press("n")
            elif isinstance(need, AckNeed):
                self.g.ack()
            elif isinstance(need, LineNeed):
                self.g.type("Elbereth")
                break
            else:
                break
        self.unblock()
        self.ev("engrave: %s" % self.g.since(m).text.replace("\n", " / ")[:120])

    def overview_branch(self) -> str:
        m = self.g.mark()
        self.g.press("#")
        self.g.type("overview")
        txt = ""
        for _ in range(5):
            if isinstance(self.g.need, (AckNeed, MenuNeed)):
                txt += self.g.text() + "\n"
                if isinstance(self.g.need, AckNeed):
                    self.g.ack()
                else:
                    self.g.select([])
            else:
                break
        self.unblock()
        txt += self.g.since(m).text
        header = "Dungeons"
        for line in txt.split("\n"):
            if line and not line.startswith(" "):
                header = line
            if "you are here" in line.lower():
                break
        if "Mines" in header:
            return "Mines"
        if "Sokoban" in header:
            return "Sokoban"
        return "Dungeons"

    # ------------------------------------------------------------ goals
    def frontier_goal(self) -> Any:
        nv = self.near_visited()
        rows = self.rows()

        def goal(x: int, y: int) -> bool:
            if not self.passable(x, y) and not self.is_closed_door(x, y):
                return False
            if self.g.obs.fact(x, y) & Fact.HERO:
                return False
            for (dx, dy) in DIRS:
                nx, ny = x + dx, y + dy
                if self.in_map(nx, ny) and rows[ny][nx] == " " and (nx, ny) not in nv:
                    return True
            return False
        return goal

    def terrain(self, x: int, y: int) -> str:
        if self.g.obs.fact(x, y) & Fact.HERO or self.is_monster(x, y):
            return self.mem.get((x, y), ".")
        return self.g.obs.cell(x, y).char

    def is_dead_end(self, x: int, y: int) -> bool:
        if self.terrain(x, y) != "#":
            return False
        nb = [(x + dx, y + dy) for (dx, dy) in DIRS
              if self.in_map(x + dx, y + dy) and self.passable(x + dx, y + dy)]
        if len(nb) <= 1:
            return True
        if len(nb) == 2:
            a, b = nb
            return (a[0] == b[0] or a[1] == b[1]) and \
                max(abs(a[0] - b[0]), abs(a[1] - b[1])) <= 1
        return False

    def search_goal(self, kind: str) -> Any:
        lv = self.lv()
        searched: dict[str, int] = lv["searched"]

        def cnt(x: int, y: int) -> int:
            return searched.get("%d,%d" % (x, y), 0)

        def ok(x: int, y: int) -> bool:
            if not self.passable(x, y):
                return False
            if cnt(x, y) >= int(lv.get("cap", 25)):
                return False
            if kind == "dead":
                if self.is_door(x, y) or (self.terrain(x, y) == "." and
                                          self.mem.get((x, y), "") == "doorway"):
                    return any(self.in_map(x + dx, y + dy) and
                               self.g.obs.cell(x + dx, y + dy).char == " "
                               for (dx, dy) in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                return self.is_dead_end(x, y)
            if self.terrain(x, y) != ".":
                return False
            # covered by a nearby search already?
            for (dx, dy) in DIRS:
                if cnt(x + dx, y + dy) >= 15:
                    return False
            walls = 0
            for (dx, dy) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if self.in_map(x + dx, y + dy) and \
                        self.g.obs.cell(x + dx, y + dy).char in "|-":
                    # wall with unknown beyond it
                    bx, by = x + 2 * dx, y + 2 * dy
                    if not self.in_map(bx, by) or self.g.obs.cell(bx, by).char == " ":
                        walls += 1
            return walls >= 1
        return ok

    def hp_low(self, frac: float) -> bool:
        s = self.g.obs.stats
        if s.hp is None or s.hp_max is None:
            return False
        return s.hp < s.hp_max * frac

    def major_hp(self) -> bool:
        s = self.g.obs.stats
        if s.hp is None or s.hp_max is None:
            return False
        return s.hp <= 5 or s.hp * 7 <= s.hp_max

    def crowd(self) -> int:
        """Non-pet monsters within 3 squares."""
        h = self.g.obs.hero
        if h is None:
            return 0
        n = 0
        for y in range(max(1, h[1] - 3), min(21, h[1] + 4)):
            for x in range(max(0, h[0] - 3), min(80, h[0] + 4)):
                if self.is_monster(x, y) and not (self.g.obs.fact(x, y) & Fact.PET):
                    n += 1
        return n

    def visible_hostile_count(self) -> int:
        h = self.g.obs.hero
        if h is None:
            return 0
        n = 0
        for y in range(1, 21):
            for x in range(80):
                if self.is_monster(x, y) and not (self.g.obs.fact(x, y) & Fact.PET):
                    if max(abs(x - h[0]), abs(y - h[1])) <= 6:
                        n += 1
        return n

    def descend_ready(self) -> bool:
        s = self.g.obs.stats
        depth = s.depth or 1
        xl = s.xl or 1
        lv = self.lv()
        on_level = self.turn - int(lv.get("arrived", 0))
        if self.hp_low(0.8):
            return False
        if on_level > 3000:
            return True
        if xl < depth + 1 and depth >= 3:
            return False
        if lv.get("explored") or xl >= depth + 2 or on_level > 700:
            return True
        return False

    def go_down(self) -> bool:
        stairs = self.g.obs.find(">")
        avoid = self.st["mines_stairs"].get(str(self.g.obs.stats.depth))
        if self.st.get("branch") == "Dungeons" and avoid is not None:
            if self.st.get("want_mines"):
                stairs = [p for p in stairs if [p[0], p[1]] == avoid]
            else:
                stairs = [p for p in stairs if [p[0], p[1]] != avoid]
        stairs = [p for p in stairs if self.stairs_block.get(p, -1) <= self.turn]
        if not stairs:
            return False
        target = stairs[0]
        h = self.g.obs.hero
        if h != target:
            r = travel(self.g, *target)
            if r.reason == "no_progress":
                path = self.bfs(lambda x, y: (x, y) == target)
                if path:
                    self.step(path[0])
                    return True
                self.stair_fail += 1
                if self.stair_fail >= 3:
                    self.stairs_block[target] = self.turn + 200
                    self.stair_fail = 0
                    self.ev("stairs %s unreachable for now" % (target,))
            else:
                self.stair_fail = 0
            if os.environ.get("B4_DEBUG"):
                self.ev("travel to > %s: %s" % (target, r))
            self.unblock()
            self.mark_visited()
            if self.g.obs.hero != target:
                return True  # progress made or interrupted; loop again
        old_depth = self.g.obs.stats.depth
        self.lv()["down"] = [target[0], target[1]]
        self.g.press(">")
        self.unblock()
        if self.g.obs.stats.depth != old_depth:
            self.on_new_level(old_depth, target)
        return True

    def on_new_level(self, old_depth: int | None, came_from: Pos | None) -> None:
        br = self.overview_branch()
        prev_branch = self.st.get("branch", "Dungeons")
        self.st["branch"] = br
        self.ev("NEW LEVEL branch=%s" % br)
        if br == "Mines" and prev_branch == "Dungeons" and came_from is not None:
            self.st["mines_stairs"][str(old_depth)] = [came_from[0], came_from[1]]
        if br == "Mines" and prev_branch == "Dungeons" and came_from is not None \
                and not self.st.get("want_mines"):
            self.st["mines_stairs"][str(old_depth)] = [came_from[0], came_from[1]]
            self.ev("entered mines; going back up")
            self.g.press("<")
            self.unblock()
            self.st["branch"] = "Dungeons"
        self.fail_edges.clear()
        self.mem.clear()
        self.lv()
        self.mark_visited()
        self.save()

    # ------------------------------------------------------------ main loop
    def update_mem(self) -> None:
        rows = self.rows()
        for y in range(1, 21):
            r = rows[y]
            for x in range(80):
                ch = r[x]
                if ch == " " or self.is_monster(x, y) or self.g.obs.fact(x, y) & Fact.HERO:
                    continue
                self.mem[(x, y)] = ch

    def run(self) -> None:
        if not self.unblock():
            return
        start_turn = self.turn
        self.progress_turn = self.turn
        self.refresh_gear()
        log("=== run start T%d depth %s" % (self.turn, self.g.obs.stats.depth))
        self.cur_depth = self.g.obs.stats.depth or 1
        self.mark_visited()
        idle_actions = 0
        for it in range(self.action_budget):
            if self.g.closed or self.g.need is None:
                return
            if not self.unblock():
                return
            if self.turn - start_turn >= self.turn_budget:
                self.ev("turn budget reached")
                break
            s = self.g.obs.stats
            if s.depth is not None and s.depth != self.cur_depth:
                old = self.cur_depth
                self.cur_depth = s.depth
                self.on_new_level(old, None)
            self.mark_visited()
            self.update_mem()
            before_t = self.turn
            self.tick()
            if self.turn == before_t:
                idle_actions += 1
                if idle_actions > 60:
                    self.ev("too many idle ticks; stopping")
                    break
            else:
                idle_actions = 0
        self.save()

    def tick(self) -> None:
        s = self.g.obs.stats
        # 1. emergencies
        if self.major_hp() and self.can_pray(800):
            self.pray()
            return
        if (s.hunger == "Weak" and self.can_pray(950)) or \
                (s.hunger in ("Fainting", "Fainted") and self.can_pray(300)):
            self.pray()
            return
        if self.elb is None and self.hp_low(0.85) and self.crowd() >= 3 \
                and self.g.obs.hero is not None:
            self.elbereth()
            self.elb = self.g.obs.hero
            self.elb_losses = 0
            return
        hostiles = [(p, t) for (p, t) in self.adjacent_hostiles()
                    if not ("floating eye" in t
                            or ("gas spore" in t and (s.hp or 0) < 30))]
        if s.hunger in ("Hungry", "Weak", "Fainting") and not hostiles \
                and not self.st.get("no_food"):
            if self.eat():
                return
            self.st["no_food"] = True
        if self.st.get("lycanthropy") and self.turn - int(self.st.get("last_prayer", -10000)) >= 800 \
                and not hostiles:
            t = self.pray()
            if "purified" in t:
                self.st["lycanthropy"] = False
            return
        if not hostiles:
            for (p, t) in self.adjacent_hostiles():
                if "floating eye" in t and self.eye_throws < 20:
                    self.eye_throws += 1
                    if self.throw_at(p):
                        return
        if hostiles and self.hp_low(0.25) and not self.can_pray(800):
            if self.quaff_unknown():
                return
        h = self.g.obs.hero
        if self.elb is not None and h != self.elb:
            self.elb = None
        if hostiles:
            meleeable = [(p, t) for (p, t) in hostiles if "floating eye" not in t]
            ignore_elb = [t for (_, t) in hostiles
                          if t.split()[0] in ("@", "A") or "minotaur" in t
                          or "shopkeeper" in t]
            if self.elb == h and self.hp_low(0.7) and self.elb_losses < 1:
                # stand on Elbereth and recover; attacking would erase it
                hp0 = s.hp or 0
                t0 = self.turn
                self.g.keys("ms")
                self.unblock()
                if not self.ms_logged:
                    self.ms_logged = True
                    self.ev("ms rest: turns %d, %s" % (self.turn - t0, self.g.last))
                if (self.g.obs.stats.hp or 0) < hp0:
                    self.elb_losses += 1
                return
            if (self.hp_low(0.5) or (len(hostiles) >= 2 and self.hp_low(0.7))) \
                    and not ignore_elb and self.turn - self.last_elb_turn > 30 \
                    and self.elb is None and h is not None:
                self.last_elb_turn = self.turn
                self.elbereth()
                self.elb = h
                self.elb_losses = 0
                return
            if meleeable:
                p, t = meleeable[0]
                self.attack(p, t)
                return
            # only never-melee monsters adjacent: step away / wait
            self.move_away([p for p, _ in hostiles])
            return
        # 1b. eat a fresh safe corpse
        k = self.kill
        if k is not None and s.hunger != "Satiated" and self.turn - k[2] < 30 \
                and k[1] in SAFE_CORPSES:
            if h == k[0]:
                self.eat(corpse_only=True)
                self.kill = None
                return
            path = self.bfs(lambda x, y: (x, y) == k[0])
            if path and len(path) < 8:
                self.step(path[0])
                return
            self.kill = None
        # 1b2. go get a thrown weapon back
        tw = self.st.get("thrown_weapon")
        if tw and tw[2] == self.lvkey() and h is not None:
            tp = (int(tw[0]), int(tw[1]))
            if h == tp:
                self.maybe_pickup("You see here several objects")
                self.st["thrown_weapon"] = None
                return
            if not self.is_monster(*tp):
                path = self.bfs(lambda x, y: (x, y) == tp)
                if path:
                    self.step(path[0])
                    return
        # 1c. hungry without food: inspect visible '%' items
        if s.hunger in ("Hungry", "Weak", "Fainting") and self.st.get("no_food"):
            seen: list[list[int]] = self.lv().setdefault("food_checked", [])
            path = self.bfs(lambda x, y: self.g.obs.cell(x, y).char == "%"
                            and [x, y] not in seen)
            if path and len(path) < 40:
                self.step(path[0])
                if self.g.obs.hero == path[-1]:
                    seen.append([path[-1][0], path[-1][1]])
                    self.st["no_food"] = False
                return
        # 2. rest if hurt
        if self.elb == h and self.hp_low(0.8):
            self.g.keys("ms")
            self.unblock()
            return
        if self.hp_low(0.6) and self.elb != h and h is not None:
            self.elbereth()
            self.elb = h
            self.elb_losses = 0
            return
        if self.hp_low(0.6) and self.visible_hostile_count() == 0:
            self.g.count("s", 20)
            self.unblock()
            return
        # 2b. stuck on a main-dungeon level: switch to the Gnomish Mines
        lv = self.lv()
        depth = s.depth or 1
        if self.st.get("branch") == "Dungeons" and not self.st.get("want_mines") \
                and depth >= 3 and self.turn - int(lv.get("arrived", 0)) > 1500 \
                and not self.g.obs.find(">"):
            self.st["want_mines"] = True
            self.ev("STUCK: switching to the Mines")
        if self.st.get("want_mines") and self.st.get("branch") == "Dungeons":
            d = str(depth)
            ms = self.st["mines_stairs"]
            if d not in ms:
                down = lv.get("down")
                others = [p for p in self.g.obs.find(">") if down and [p[0], p[1]] != down]
                if others:
                    ms[d] = [others[0][0], others[0][1]]
                    self.ev("mines stairs here: %s" % (others[0],))
            if d in ms:
                if self.go_down():
                    return
            elif depth <= 1:
                self.st["want_mines"] = False
            else:
                r = travel_to(self.g, "<")
                self.unblock()
                if r.ok:
                    self.g.press("<")
                    self.unblock()
                elif r.reason == "no_progress":
                    self.st["want_mines"] = False
                return
        # 3. descend
        if self.g.obs.find(">") and self.descend_ready():
            if self.go_down():
                return
        # 4. explore
        path = self.bfs(self.frontier_goal())
        if os.environ.get("B4_DEBUG"):
            self.ev("frontier path %s" % (path[:3] if path else None,))
        if path:
            self.step(path[0])
            return
        lv = self.lv()
        if not lv.get("explored"):
            lv["explored"] = True
            self.ev("level explored (no frontier)")
            if self.g.obs.find(">"):
                return
        # 5. search for hidden
        h = self.g.obs.hero
        assert h is not None
        for kind in ("dead", "wall"):
            sg = self.search_goal(kind)
            if sg(*h):
                sk = "%d,%d" % h
                lv["searched"][sk] = lv["searched"].get(sk, 0) + 10
                self.g.count("s", 10)
                self.unblock()
                return
            path = self.bfs(sg)
            if path:
                self.step(path[0])
                return
        # nothing to do: allow more searching everywhere
        lv["cap"] = int(lv.get("cap", 25)) + 20
        self.ev("nothing to do; search cap now %d" % lv["cap"])
        self.g.count("s", 20)
        self.unblock()

    def move_away(self, threats: list[Pos]) -> None:
        h = self.g.obs.hero
        assert h is not None
        best: Pos | None = None
        bestd = -1
        for (dx, dy) in DIRS:
            n = (h[0] + dx, h[1] + dy)
            if not self.in_map(*n) or not self.passable(*n) or self.is_monster(*n):
                continue
            if not self.can_step(h, n):
                continue
            d = min(max(abs(n[0] - t[0]), abs(n[1] - t[1])) for t in threats)
            if d > bestd:
                best, bestd = n, d
        if best is not None and bestd >= 2:
            self.step(best)
        else:
            self.g.count("s", 1)
            self.unblock()


def main(game: Game) -> None:
    bot = Bot(game)
    try:
        bot.run()
    except GameOver:
        log("GAME OVER")
    finally:
        try:
            bot.save()
        except Exception:
            pass
    if game.closed:
        log("LAST MESSAGES: " + " | ".join(m.text for m in game.log.last(40)))
    if game.ending:
        log("ENDING:", game.ending)
    log(game.screen())
