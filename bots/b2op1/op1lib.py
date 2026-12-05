"""op1 helpers: prompt settling, map reading, travel, fighting, exploring."""

from __future__ import annotations

import json
import os
from collections import deque
from typing import Callable

from nhsdk import Game, KeyNeed, YnNeed, MenuNeed, AckNeed, LineNeed, PositionNeed
from nhsdk.game import InvalidAction

DIRS: dict[str, tuple[int, int]] = {
    "h": (-1, 0), "l": (1, 0), "k": (0, -1), "j": (0, 1),
    "y": (-1, -1), "u": (1, -1), "b": (-1, 1), "n": (1, 1),
}
KEY_OF: dict[tuple[int, int], str] = {v: k for k, v in DIRS.items()}

MEM_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mem.json")

WALKABLE = set(".#<>{_%)[?!/=*(\"$`,:;|-+^}0")  # refined per cell below
ITEM_CHARS = set(")[%?!/=*(\"$")
MONSTER_CHARS = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ@&';:~")
SAFE_CORPSES = {
    "newt", "jackal", "sewer rat", "grid bug", "lichen", "gnome", "gnome lord",
    "gnome king", "dwarf", "hill orc", "Mordor orc", "Uruk-hai", "orc", "hobbit",
    "giant rat", "fox", "coyote", "gecko", "iguana", "pony", "acid blob",
    "floating eye", "giant beetle", "rothe", "goblin", "hobgoblin", "werejackal",
    "jackalwere", "gnome mummy", "hill giant", "dwarf lord", "baby crocodile",
    "giant ant", "large kobold", "wolf", "warg", "winter wolf cub", "bugbear",
    "dingo", "rock piercer", "red mold", "brown mold", "shrieker", "violet fungus",
    "cave spider", "gnoll", "manes", "imp", "lemming", "little dog",
}
SAFE_CORPSES -= {"werejackal", "jackalwere", "gnome mummy", "manes", "imp",
                 "little dog", "large kobold", "cave spider", "brown mold", "red mold"}
import re as _re
WANT = _re.compile(r"food ration|cram ration|lembas|dwarvish iron helm|hard hat|"
                   r"mithril|pick-axe|apple|orange|banana|melon|carrot|"
                   r"fortune cookie|pancake|K-ration|C-ration|dwarvish cloak|hooded cloak|"
                   r"elven leather helm|orcish helm|dented pot|leather armor|ring mail|"
                   r"studded|scale mail|splint mail|banded mail|chain mail|"
                   r"low boots|high boots|iron shoes|walking shoes|jackboots|"
                   r"leather gloves|gauntlets|gloves")
PEACEFUL_SKIP = set("@")  # humans: often peaceful/shopkeepers; handled by prompt


def prompt_letters(prompt: str) -> list[str]:
    """Item letters offered in a prompt like 'What do you want to eat? [a-cf or ?*]'."""
    if "[" not in prompt:
        return []
    inner = prompt.rsplit("[", 1)[1].split("]")[0].split(" or ")[0]
    out: list[str] = []
    i = 0
    while i < len(inner):
        c = inner[i]
        if i + 2 < len(inner) and inner[i + 1] == "-" and inner[i + 2].isalpha():
            for o in range(ord(c), ord(inner[i + 2]) + 1):
                out.append(chr(o))
            i += 3
            continue
        if c.isalpha() or c == "$":
            out.append(c)
        i += 1
    return out


def load_mem() -> dict[str, object]:
    try:
        with open(MEM_PATH) as f:
            d = json.load(f)
            assert isinstance(d, dict)
            return d
    except (OSError, ValueError, AssertionError):
        return {}


def save_mem(m: dict[str, object]) -> None:
    with open(MEM_PATH, "w") as f:
        json.dump(m, f)


class Bot:
    def __init__(self, game: Game, verbose: bool = True) -> None:
        self.g = game
        self.verbose = verbose
        self.seen_e: set[int] = set()
        self.log: list[str] = []
        self.mem = load_mem()
        self.peaceful: set[tuple[int, int, str]] = set()
        self.bad_edges: set[tuple[int, int, int, int]] = set()
        self.peaceful_chars: set[str] = set()
        self.counts: dict[str, int] = {}
        self.stop_reason = ""
        self._absorb()

    # ------------------------------------------------------------ messages
    def _absorb(self) -> None:
        if self.g.closed and self.g._obs is None:
            return
        for m in self.g.obs.messages:
            if m.e not in self.seen_e:
                self.seen_e.add(m.e)
                self.log.append(m.text)
                if self.verbose:
                    print("  msg:", m.text)

    def recent(self, n: int = 6) -> str:
        return " | ".join(self.log[-n:])

    # ------------------------------------------------------------ status
    def st(self, name: str) -> str:
        return self.g.obs.status_text(name) or ""

    def hp(self) -> tuple[int, int]:
        try:
            return int(self.st("hitpoints")), int(self.st("hitpoints-max"))
        except ValueError:
            return 1, 1

    def turn(self) -> int:
        try:
            return int(self.st("time"))
        except ValueError:
            return 0

    def dlvl(self) -> int:
        t = self.st("dungeon-level")
        digits = "".join(c for c in t if c.isdigit())
        return int(digits) if digits else 0

    def hunger(self) -> str:
        return self.st("hunger").strip()

    def conds(self) -> list[str]:
        return [c.text for c in self.g.obs.conditions]

    def me(self) -> tuple[int, int]:
        c = self.g.obs.cursor
        assert c is not None
        return c

    # ------------------------------------------------------------ acting
    def dir_key(self, k: str) -> None:
        """Press a direction/move key only when the game wants a key, never as a y/n answer."""
        need = self.g.need
        if isinstance(need, YnNeed):
            print("  !! refusing to send direction %r to yn prompt: %s" % (k, need.prompt))
            self.g.press("n")
            self._absorb()
            return
        if not isinstance(need, KeyNeed):
            self.settle()
            if not isinstance(self.g.need, KeyNeed):
                return
        self.act_key(k)

    def act_key(self, k: str | int) -> None:
        try:
            self.g.press(k)
        except InvalidAction as e:
            print("  invalid:", e)
        self._absorb()

    def settle(self, yn_default: str = "n", max_steps: int = 30) -> None:
        """Answer incidental prompts until the game wants a command."""
        for _ in range(max_steps):
            if self.g.closed:
                return
            need = self.g.need
            if need is None:
                return
            if isinstance(need, KeyNeed) and need.kind == "command":
                return
            if isinstance(need, AckNeed):
                txt = self.g.text()
                if txt.strip() and self.verbose:
                    print("  ack:", txt.replace("\n", " / ")[:300])
                self.g.ack()
            elif isinstance(need, YnNeed):
                p = need.prompt
                if self.verbose:
                    print("  yn:", p)
                if "Really attack" in p:
                    self.g.press("n")
                elif "eat it?" in p or "eat one?" in p:
                    self.g.press("n")
                elif need.choices and yn_default not in need.choices:
                    self.g.cancel()
                else:
                    self.g.press(yn_default)
            elif isinstance(need, MenuNeed):
                if self.verbose:
                    print("  menu:", self.g.text()[:300].replace("\n", " / "))
                self.g.cancel()
            else:
                if self.verbose:
                    print("  cancel need:", need)
                self.g.cancel()
            self._absorb()

    def do(self, *keys: str | int) -> None:
        for k in keys:
            if self.g.closed:
                return
            self.act_key(k)
        self.settle()

    # ------------------------------------------------------------ map
    def rows(self) -> list[str]:
        return self.g.obs.rows()

    def ch(self, x: int, y: int) -> str:
        if 0 <= y < 21 and 0 <= x < 80:
            return self.g.obs.cell(x, y).char
        return " "

    def is_pet(self, x: int, y: int) -> bool:
        return self.g.obs.cell(x, y).inverse and self.ch(x, y) in MONSTER_CHARS

    def is_monster(self, x: int, y: int) -> bool:
        c = self.ch(x, y)
        if (x, y) == self.me():
            return False
        if c not in MONSTER_CHARS:
            return False
        cell = self.g.obs.cell(x, y)
        # ':' and ';' can be dog food / fountain? ':' lizard/newt; ';' sea monster
        # '~' is long worm tail, "'" golem, '&' demon
        if c == ":" and cell.color in ("gray",):  # unlikely; keep
            return True
        return not cell.inverse

    def passable(self, x: int, y: int) -> bool:
        c = self.ch(x, y)
        if c == " ":
            return False
        cell = self.g.obs.cell(x, y)
        if c in "|-":
            # open door is shown | or - in brown/orange; walls are gray
            return cell.color in ("brown", "orange", "yellow")
        if c == "+":
            return cell.color in ("brown", "orange", "yellow")  # closed door
        if c in "}":  # water/lava
            return False
        if c == "0":
            return False
        if c == "#":
            return cell.color != "green"  # tree is green #
        return True

    def find_char(self, c: str) -> list[tuple[int, int]]:
        return self.g.obs.find(c)

    def adjacent_monsters(self) -> list[tuple[int, int]]:
        mx, my = self.me()
        out = []
        for dx, dy in DIRS.values():
            x, y = mx + dx, my + dy
            if self.is_monster(x, y) and (x, y, self.ch(x, y)) not in self.peaceful \
                    and self.ch(x, y) not in self.peaceful_chars and not self.dont_touch(x, y):
                out.append((x, y))
        return out

    def dont_touch(self, x: int, y: int) -> bool:
        c = self.ch(x, y)
        col = self.g.obs.cell(x, y).color
        if c == "e" and col == "blue":  # floating eye: never melee
            return True
        if c == "F" and col not in ("brightgreen", "magenta", "brightmagenta"):
            return True  # molds: passive damage; they never move
        return False

    def visible_monsters(self) -> list[tuple[int, int]]:
        mx, my = self.me()
        out = []
        for y in range(1, 21):
            for x in range(0, 80):
                if self.is_monster(x, y) and (x, y) != (mx, my):
                    out.append((x, y))
        return out

    def bfs(self, goal: Callable[[int, int], bool], avoid_monsters: bool = True,
            ) -> list[tuple[int, int]] | None:
        """Shortest path over passable known squares to a goal; path excludes start."""
        start = self.me()
        prev: dict[tuple[int, int], tuple[int, int] | None] = {start: None}
        q = deque([start])
        while q:
            cur = q.popleft()
            if cur != start and goal(*cur):
                path = []
                n: tuple[int, int] | None = cur
                while n is not None and n != start:
                    path.append(n)
                    n = prev[n]
                return path[::-1]
            cx, cy = cur
            for dx, dy in DIRS.values():
                nx, ny = cx + dx, cy + dy
                if (nx, ny) in prev or not (0 < nx < 80 and 0 < ny < 21):
                    continue
                if not self.passable(nx, ny):
                    continue
                # doorways: no diagonal moves into or out of door squares
                if dx and dy and (self.is_door(nx, ny) or self.is_door(cx, cy)):
                    continue
                if (cx, cy, nx, ny) in self.bad_edges:
                    continue
                if avoid_monsters and self.is_monster(nx, ny) and not goal(nx, ny):
                    continue
                prev[(nx, ny)] = cur
                q.append((nx, ny))
        return None

    def is_door(self, x: int, y: int) -> bool:
        c = self.ch(x, y)
        col = self.g.obs.cell(x, y).color
        if c in "|-+" and col in ("brown", "orange", "yellow"):
            return True
        # broken door / doorless doorway is '.' inside a wall line: detect by wall neighbours
        if c not in "|-+ #":
            l, r = self.ch(x - 1, y), self.ch(x + 1, y)
            u, d = self.ch(x, y - 1), self.ch(x, y + 1)
            def gray(a: int, b: int) -> bool:
                return self.g.obs.cell(a, b).color == "gray"
            if (l in "-|" and r in "-|" and gray(x - 1, y) and gray(x + 1, y)) or \
                    (u in "|-" and d in "|-" and gray(x, y - 1) and gray(x, y + 1)):
                return True
        return False

    # ------------------------------------------------------------ travel
    def travel(self, x: int, y: int) -> bool:
        self.counts['travel'] = self.counts.get('travel', 0) + 1
        """Use the _ travel command to go to (x, y). Returns True if we arrived."""
        self.act_key("_")
        need = self.g.need
        tries = 0
        while not isinstance(need, PositionNeed) and tries < 4:
            tries += 1
            if isinstance(need, MenuNeed):  # first-time farlook tip
                self.g.select([])
            elif isinstance(need, AckNeed):
                self.g.ack()
            else:
                self.settle()
                return False
            self._absorb()
            need = self.g.need
        if isinstance(need, PositionNeed):
            try:
                self.g.position(x, y)
            except InvalidAction as e:
                print("  travel invalid", e)
                self.g.cancel()
            self._absorb()
            # some builds ask to confirm with '.' after a position
            if isinstance(self.g.need, PositionNeed):
                self.act_key(".")
        self.settle()
        return self.me() == (x, y)


# ====================================================================== play
class Player(Bot):
    def __init__(self, game: Game, verbose: bool = True) -> None:
        super().__init__(game, verbose)
        lv = self.mem.get("levels")
        self.levels: dict[str, dict[str, list[list[int]]]] = lv if isinstance(lv, dict) else {}
        self.bad_targets: set[tuple[int, int]] = set()
        self.last_pos = (-1, -1)
        self.stuck = 0
        self.no_food_turn = -9999
        self.level_budget = 500
        self.dive = 2
        self.elbereth_pos = (-1, -1)
        self.avoid_mines = True
        self.last_ac = 99
        self.counts: dict[str, int] = {}

    def is_monster(self, x: int, y: int) -> bool:
        if [x, y] in self.statues():
            return False
        return super().is_monster(x, y)

    def passable(self, x: int, y: int) -> bool:
        if [x, y] in self.statues() or [x, y] in self.traps():
            return False
        return super().passable(x, y)

    def persist(self) -> None:
        self.mem["levels"] = self.levels
        save_mem(self.mem)

    def lvkey(self) -> str:
        return str(self.dlvl())

    def lvl(self) -> dict[str, list[list[int]]]:
        k = self.lvkey()
        if k not in self.levels:
            self.levels[k] = {"visited": [], "searched": [], "bad": []}
        return self.levels[k]

    def traps(self) -> list[list[int]]:
        lv = self.lvl()
        if "traps" not in lv:
            lv["traps"] = []
        return lv["traps"]

    def statues(self) -> list[list[int]]:
        lv = self.lvl()
        if "statues" not in lv:
            lv["statues"] = []
        return lv["statues"]

    def mark_visited(self) -> None:
        if self.g.closed:
            return
        x, y = self.me()
        v = self.lvl()["visited"]
        if [x, y] not in v:
            v.append([x, y])

    def visited_set(self) -> set[tuple[int, int]]:
        return {(a, b) for a, b in self.lvl()["visited"]}

    def seen_set(self) -> set[tuple[int, int]]:
        s = set()
        for (x, y) in self.visited_set():
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    s.add((x + dx, y + dy))
        return s

    def frontier(self) -> set[tuple[int, int]]:
        seen = self.seen_set()
        bad = {(a, b) for a, b in self.lvl()["bad"]}
        out = set()
        for y in range(1, 21):
            for x in range(1, 80):
                if (x, y) in bad or not self.passable(x, y) or self.ch(x, y) == "^":
                    continue
                if self.is_monster(x, y):
                    continue
                for dx, dy in DIRS.values():
                    nx, ny = x + dx, y + dy
                    if 1 <= ny <= 20 and 1 <= nx < 80 and self.ch(nx, ny) == " " and (nx, ny) not in seen:
                        out.add((x, y))
                        break
        return out

    # ------------------------------------------------------------ actions
    def step(self, x: int, y: int) -> None:
        self.counts['step'] = self.counts.get('step', 0) + 1
        mx, my = self.me()
        d = (x - mx, y - my)
        if d not in KEY_OF:
            return
        k = KEY_OF[d]
        if self.is_monster(x, y):
            if self.dont_touch(x, y):
                return
            self.attack(k)
            return
        c = self.ch(x, y)
        if c == "+" and self.is_door(x, y) and d[0] * d[1] == 0:
            self.act_key("o")
            if isinstance(self.g.need, KeyNeed) and self.g.need.kind == "direction":
                self.dir_key(k)
            self.settle()
            if "locked" in self.recent(2):
                self.lvl()["bad"].append([x, y])
                self.traps().append([x, y])
            return
        self.dir_key(k)
        need = self.g.need
        if isinstance(need, YnNeed) and "Really step onto" in need.prompt:
            risky = any(w in need.prompt for w in ("polymorph", "fire", "level tele", "portal", "spiked pit", "bear trap", "web", "land mine"))
            print("  trap prompt:", need.prompt, "-> ", "n" if risky else "y")
            self.g.press("n" if risky else "y")
            self._absorb()
            if risky:
                self.lvl()["bad"].append([x, y])
                self.traps().append([x, y])
        self.settle()
        if "locked" in self.recent(2) and c == "+":
            self.lvl()["bad"].append([x, y])
            self.traps().append([x, y])  # impassable for my BFS
        r = self.recent(2)
        if ("You see here" in r or "several objects" in r or "many objects" in r) and \
                (WANT.search(r) or "several" in r) and not self.adjacent_monsters():
            self.loot_here()
        self.mark_visited()

    def attack(self, k: str) -> None:
        self.counts['attack'] = self.counts.get('attack', 0) + 1
        mx, my = self.me()
        dx, dy = DIRS[k]
        tc = self.ch(mx + dx, my + dy)
        if tc in " I":
            self.act_key("F")  # unseen attacker: forcefight the square
        self.dir_key(k)
        need = self.g.need
        if isinstance(need, YnNeed) and "Really attack" in need.prompt:
            self.g.press("n")
            self._absorb()
            mx, my = self.me()
            dx, dy = DIRS[k]
            self.peaceful.add((mx + dx, my + dy, self.ch(mx + dx, my + dy)))
        self.settle()
        if "is in the way" in self.recent(2) or "Really attack" in self.recent(2):
            mx, my = self.me()
            dx, dy = DIRS[k]
            self.peaceful.add((mx + dx, my + dy, self.ch(mx + dx, my + dy)))
            if self.ch(mx + dx, my + dy) == "@":
                self.peaceful_chars.add("@")
        if any(w in self.recent(2) for w in ("attack a statue", "harmlessly attack", "statue", "cannot move past")):
            mx, my = self.me()
            dx, dy = DIRS[k]
            self.statues().append([mx + dx, my + dy])
        import re
        kills = re.findall(r"You kill the (.+?)!", self.recent(3))
        if kills and not self.g.closed:
            name = kills[-1]
            self.kills = getattr(self, "kills", 0) + 1
            want = self.hunger() != "Satiated" and name in SAFE_CORPSES
            print("  KILL", name, "hunger=%r" % self.hunger(), "eat?", want)
            mx0, my0 = self.me()
            ddx, ddy = DIRS[k]
            if not want and self.ch(mx0 + ddx, my0 + ddy) in "[)(" and not self.adjacent_monsters():
                self.dir_key(k)
                self.settle()
                if self.me() == (mx0 + ddx, my0 + ddy):
                    self.loot_here()
                return
            if want and name in SAFE_CORPSES and not self.adjacent_monsters():
                mx, my = self.me()
                dx, dy = DIRS[k]
                self.dir_key(k)
                self.settle()
                if self.me() == (mx + dx, my + dy):
                    self.eat_floor(name)

    def eat_floor(self, name: str) -> bool:
        self.act_key("e")
        for _ in range(4):
            need = self.g.need
            if isinstance(need, YnNeed) and "here; eat" in need.prompt:
                if name in need.prompt:
                    print("  eating corpse:", need.prompt)
                    self.g.press("y")
                    self._absorb()
                    self.settle(yn_default="y")
                    return True
                self.g.press("n")
                self._absorb()
                continue
            break
        if isinstance(self.g.need, YnNeed):
            self.g.cancel()
            self._absorb()
        self.settle()
        return False

    def kick(self, k: str) -> None:
        for _ in range(6):
            self.act_key("^D")
            if isinstance(self.g.need, KeyNeed) and self.g.need.kind == "direction":
                self.act_key(k)
            self.settle()
            r = self.recent(2)
            if "WHAMM" not in r:
                break

    def can_pray(self) -> bool:
        last = self.mem.get("last_prayer")
        t = self.turn()
        if not isinstance(last, int):
            return t > 150
        return t - last > 1000

    def pray(self) -> None:
        print("  *** PRAYING at turn", self.turn(), "hp", self.hp())
        self.mem["last_prayer"] = self.turn()
        save_mem(self.mem)
        self.act_key("#")
        if isinstance(self.g.need, LineNeed):
            self.g.type("pray")
            self._absorb()
        self.settle(yn_default="y")

    def eat(self) -> bool:
        self.counts['eat'] = self.counts.get('eat', 0) + 1
        self.act_key("e")
        for _ in range(3):
            need = self.g.need
            if isinstance(need, YnNeed) and "here; eat" in need.prompt:
                self.g.press("n")
                self._absorb()
                continue
            if isinstance(need, YnNeed):
                letters = prompt_letters(need.prompt)
                print("  eat prompt:", need.prompt, letters)
                if letters:
                    self.g.press(letters[0])
                    self._absorb()
                    self.settle(yn_default="y")
                    return True
                self.g.cancel()
                self._absorb()
                return False
            break
        self.settle()
        return False

    def loot_here(self) -> list[str]:
        """Pick up wanted items on this square. Returns names picked."""
        self.counts["loot"] = self.counts.get("loot", 0) + 1
        msgs = self.recent(3)
        single = _re.search(r"You see here (.+?)\.", msgs)
        if single and "several" not in msgs:
            if not WANT.search(single.group(1)) or "corpse" in single.group(1):
                return []
        self.act_key(",")
        got: list[str] = []
        need = self.g.need
        if isinstance(need, MenuNeed):
            rows = [r for r in self.g.menu_rows() if r.selectable]
            pick = [r for r in rows if WANT.search(r.text) and "corpse" not in r.text]
            got = [r.text for r in pick]
            self.g.select(pick)
            self._absorb()
        self.settle()
        if single and not got:
            got = [single.group(1)]
        if got:
            print("  LOOT:", got)
            self.wear_all()
        return got

    def wear_all(self) -> None:
        for _ in range(4):
            self.act_key("W")
            need = self.g.need
            if isinstance(need, YnNeed):
                ls = prompt_letters(need.prompt)
                if ls:
                    self.g.press(ls[0])
                    self._absorb()
                    self.settle()
                    if "You are now wearing" not in self.recent(3) and "finish your dressing" not in self.recent(3):
                        break
                    continue
                self.g.cancel()
                self._absorb()
            self.settle()
            break

    def engrave_elbereth(self) -> bool:
        self.counts["elbereth"] = self.counts.get("elbereth", 0) + 1
        self.act_key("E")
        for _ in range(8):
            need = self.g.need
            if isinstance(need, YnNeed):
                if "write with" in need.prompt:
                    self.g.press("-")
                elif "add to the current engraving" in need.prompt:
                    self.g.press("n")
                elif "Do you want to" in need.prompt:
                    self.g.press("n")
                else:
                    print("  E yn?", need.prompt)
                    self.g.cancel()
            elif isinstance(need, LineNeed):
                self.g.type("Elbereth")
                self._absorb()
                break
            elif isinstance(need, AckNeed):
                self.g.ack()
            elif isinstance(need, MenuNeed):
                print("  E menu?", self.g.text()[:200])
                self.g.cancel()
            else:
                break
            self._absorb()
        self.settle()
        ok = "Elbereth" in self.recent(4) or "write in the dust" in self.recent(4)
        self.elbereth_pos = self.me() if not self.g.closed else (-1, -1)
        return ok

    def rest(self, n: int = 20) -> None:
        self.counts['rest'] = self.counts.get('rest', 0) + 1
        for c in str(n):
            self.act_key(c)
        self.act_key("s")
        self.settle()

    # ------------------------------------------------------------ loop
    def hostile_near(self, r: int = 6) -> list[tuple[int, int]]:
        mx, my = self.me()
        return [(x, y) for (x, y) in self.visible_monsters()
                if max(abs(x - mx), abs(y - my)) <= r
                and (x, y, self.ch(x, y)) not in self.peaceful and not self.dont_touch(x, y)
                and self.ch(x, y) not in self.peaceful_chars]

    def go_toward(self, goal: Callable[[int, int], bool]) -> bool:
        path = self.bfs(goal)
        if not path:
            return False
        before = self.me()
        self.step(*path[0])
        if not self.g.closed and self.me() == before and not self.is_monster(*path[0]):
            self.stuck += 1
            self.bad_edges.add((before[0], before[1], path[0][0], path[0][1]))
        else:
            self.stuck = 0
        return True

    def search_spot(self) -> bool:
        self.counts['search_spot'] = self.counts.get('search_spot', 0) + 1
        """No frontier: go to an unsearched dead end / wall-adjacent spot and search."""
        searched = {(a, b) for a, b in self.lvl()["searched"]}
        vis = self.visited_set()

        def cand(x: int, y: int) -> bool:
            if (x, y) in searched or not self.passable(x, y):
                return False
            if self.ch(x, y) not in ".#":
                return False
            blanks = sum(1 for dx, dy in DIRS.values() if self.ch(x + dx, y + dy) in " |-")
            return blanks >= 5 and (x, y) in vis | {(x, y)}
        path = self.bfs(cand)
        if path is None:
            return False
        tx, ty = path[-1]
        for _ in range(len(path) + 5):
            if self.me() == (tx, ty) or self.hostile_near(2):
                break
            p = self.bfs(lambda a, b: (a, b) == (tx, ty))
            if not p:
                break
            self.step(*p[0])
        if self.me() == (tx, ty):
            self.rest(25)
            self.lvl()["searched"].append([tx, ty])
        else:
            self.lvl()["searched"].append([tx, ty])
        return True

    def up_here(self) -> list[tuple[int, int]]:
        """Our square if the last messages say we are on an up staircase."""
        return [self.me()] if list(self.me()) in self.ups() else []

    def ups(self) -> list[list[int]]:
        lv = self.lvl()
        if "up" not in lv:
            lv["up"] = []
        for (x, y) in self.find_char("<"):
            if [x, y] not in lv["up"]:
                lv["up"].append([x, y])
        return lv["up"]

    def overview(self) -> str:
        self.act_key("^O")
        txt = ""
        if isinstance(self.g.need, (MenuNeed, AckNeed)):
            txt = self.g.text()
        if isinstance(self.g.need, MenuNeed):
            self.g.select([])
            self._absorb()
        self.settle()
        return txt

    def in_mines(self) -> bool:
        section = ""
        for line in self.overview().splitlines():
            if line and not line.startswith(" "):
                section = line
            if "You are here" in line:
                return "Mines" in section
        return False

    def excluded_down(self) -> list[list[int]]:
        lv = self.lvl()
        if "no_down" not in lv:
            lv["no_down"] = []
        return lv["no_down"]

    def find_down_main(self) -> bool:
        return bool(self.down_stairs())

    def down_stairs(self) -> list[tuple[int, int]]:
        ex = self.excluded_down()
        lv = self.lvl()
        if "down" not in lv:
            lv["down"] = []
        for (x, y) in self.find_char(">"):
            if [x, y] not in lv["down"]:
                lv["down"].append([x, y])
        return [(x, y) for x, y in lv["down"] if [x, y] not in ex]

    def descend(self) -> bool:
        self.counts['descend'] = self.counts.get('descend', 0) + 1
        st = self.down_stairs()
        if not st:
            return False
        tx, ty = st[0]
        if self.me() != (tx, ty):
            p = self.bfs(lambda a, b: (a, b) == (tx, ty))
            if self.me() != (tx, ty):
                if p:
                    self.step(*p[0])
                else:
                    self.rest(2)
                return False
        d0 = self.dlvl()
        self.do(">")
        if self.dlvl() != d0 and self.avoid_mines and 2 <= d0 <= 4 and self.in_mines():
            print("  MINES detected on arrival; going back up")
            self.do("<")
            if self.dlvl() == d0:
                self.excluded_down().append([tx, ty])
                self.persist()
        return self.dlvl() != d0

    def play(self, max_actions: int = 600, max_dlvl: int = 99,
             stop_on_new_level: bool = False) -> str:
        start_lvl = self.dlvl()
        self.lvl()["bad"] = []
        level_turn0 = self.turn()
        for i in range(max_actions):
            if self.g.closed:
                return "closed"
            self.settle()
            if self.g.closed:
                return "closed"
            if self.dlvl() != start_lvl:
                start_lvl = self.dlvl()
                level_turn0 = self.turn()
                self.persist()
                if stop_on_new_level:
                    return "new level %d" % start_lvl
            self.mark_visited()
            self.ups()
            hp, hpmax = self.hp()
            adj = self.adjacent_monsters()
            if (hp < 6 or hp * 7 <= hpmax) and self.can_pray():
                self.pray()
                continue
            if hp * 3 < hpmax and self.hostile_near(5) and not self.can_pray():
                up = [(a, b) for a, b in self.ups()]
                if self.me() in self.up_here():
                    print("  FLEE upstairs")
                    self.do("<")
                    continue
                if up:
                    p = self.bfs(lambda a, b: (a, b) in set(up), avoid_monsters=True)
                    if p and len(p) <= 25:
                        self.step(*p[0])
                        continue
            got_hit = any(w in self.recent(3) for w in ("hits!", "bites!", "swings", "thrusts", "stings", "touches you"))
            if (hp * 3 < hpmax or hp < 8) and adj and not (self.me() == self.elbereth_pos and got_hit):
                if self.me() != self.elbereth_pos:
                    self.engrave_elbereth()
                    continue
                # standing on Elbereth: wait, do not attack (attacking erases it)
                self.act_key("m")
                self.act_key("s")
                self.settle()
                if "flee" not in self.recent(3) and hp < 6 and self.can_pray():
                    self.pray()
                continue
            if hp * 3 < hpmax and not adj:
                self.rest(10)
                continue
            h = self.hunger()
            if h in ("Hungry", "Weak", "Fainting") and not adj and \
                    (h != "Hungry" or self.turn() - self.no_food_turn > 200):
                if not self.eat():
                    self.no_food_turn = self.turn()
                    last = self.mem.get("last_prayer")
                    long_ago = not isinstance(last, int) or self.turn() - last > 800
                    if h in ("Fainting", "Fainted") and long_ago:
                        self.pray()
                    elif h != "Hungry" and self.can_pray():
                        self.pray()
                    elif h != "Hungry":
                        self.rest(20)
                continue
            if not adj and ("ghost" in self.recent(3) or "It hits" in self.recent(3)
                            or "It bites" in self.recent(3) or "It touches" in self.recent(3)):
                mx, my = self.me()
                vis = self.visited_set()
                hid = [(mx + dx, my + dy) for dx, dy in DIRS.values()
                       if self.ch(mx + dx, my + dy) in " I" and (mx + dx, my + dy) in vis]
                if hid:
                    adj = hid[:1]
            try:
                ac = int(self.st("armor-class"))
            except ValueError:
                ac = 99
            if not adj and ac > self.last_ac and "Were" not in self.st("title"):
                self.act_key("W")
                need = self.g.need
                if isinstance(need, YnNeed):
                    ls = prompt_letters(need.prompt)
                    if ls:
                        self.g.press(ls[0])
                        self._absorb()
                    else:
                        self.g.cancel()
                self.settle()
            self.last_ac = ac
            if adj:
                mx, my = self.me()
                x, y = adj[0]
                self.attack(KEY_OF[(x - mx, y - my)])
                continue
            near = self.hostile_near(3)
            if near:
                tgt = set(near)
                if self.go_toward(lambda a, b: any(max(abs(a - x), abs(b - y)) <= 1 for x, y in tgt)):
                    continue
            if hp * 2 < hpmax:
                self.rest(10)
                continue
            # pick up gold underfoot
            if "$" in self.recent(1) and "see here" in self.recent(1):
                self.do(",")
            fr = self.frontier()
            lv = self.lvl()
            if "arrived" not in lv:
                lv["arrived"] = [[self.turn()]]
            on_level = self.turn() - lv["arrived"][0][0]
            if on_level > 1200 and self.excluded_down() and not self.find_down_main():
                print("  giving up on main stairs: allowing the Mines")
                lv["no_down"] = []
                self.avoid_mines = False
            try:
                xl = int(self.st("experience-level"))
            except ValueError:
                xl = 1
            depth_ok = self.dlvl() < min(max_dlvl, xl + self.dive)
            if self.down_stairs() and depth_ok and (not fr or on_level > self.level_budget):
                sx, sy = self.down_stairs()[0]
                if self.bfs(lambda a, b: (a, b) == (sx, sy), avoid_monsters=False) or self.me() == (sx, sy):
                    self.descend()
                    continue
            if fr:
                if self.stuck > 3:
                    mx, my = self.me()
                    # blacklist nearest frontier we are stuck on
                    p = self.bfs(lambda a, b: (a, b) in fr)
                    if p:
                        self.lvl()["bad"].append(list(p[-1]))
                    self.stuck = 0
                    continue
                if self.go_toward(lambda a, b: (a, b) in fr):
                    continue
                if self.bfs(lambda a, b: (a, b) in fr, avoid_monsters=False):
                    self.rest(3)  # blocked by a monster we will not attack; wait
                    continue
                for (a, b) in fr:
                    self.lvl()["bad"].append([a, b])
                continue
            if self.down_stairs() and not depth_ok:
                # explored and too shallow an XL for deeper: wander/search for XP
                self.rest(20)
                continue
            if not self.search_spot():
                self.lvl()["searched"] = []
                self.rest(15)
        self.persist()
        return "max actions"
