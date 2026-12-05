"""b3op2 library: exploration, combat, survival helpers."""
from __future__ import annotations

import json
import os
import time
from collections import deque
from typing import Any

from nhsdk import (AckNeed, Fact, Game, KeyNeed, LineNeed, MenuNeed,
                   PositionNeed, YnNeed, look, settle, travel, travel_to)

HERE = os.path.dirname(os.path.abspath(__file__))
STATE_FILE = os.path.join(HERE, "state.json")

DIRS: dict[tuple[int, int], str] = {
    (-1, 0): "h", (1, 0): "l", (0, -1): "k", (0, 1): "j",
    (-1, -1): "y", (1, -1): "u", (-1, 1): "b", (1, 1): "n",
}
WALK = set(".#<>{_%)[!?/=\"*($^+|-")
MONCH = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ@&;:'~")
SAFE_CORPSES = ("newt", "jackal", "sewer rat", "grid bug", "fox", "coyote",
                "gnome", "gnome lord", "gnome king", "dwarf", "dwarf lord",
                "hill orc", "Mordor orc", "Uruk-hai", "rabbit", "giant rat",
                "lichen", "hobbit", "gecko", "pony", "goblin", "hobgoblin",
                "giant bat", "dingo", "iguana", "baby crocodile", "acid blob",
                "wolf", "jaguar", "ape", "monkey", "warg", "giant beetle",
                "rock piercer", "Woodland-elf", "Green-elf", "Grey-elf",
                "horse", "jackal", "rothe", "cave spider")
FOOD_WORDS = ("food ration", "cram ration", "lembas", "fortune cookie",
              "apple", "carrot", "melon", "orange", "pear", "banana",
              "slime mold", "pancake", "cream pie", "candy bar", "K-ration",
              "C-ration", "tripe ration", "meatball", "kelp frond",
              "eucalyptus leaf")

ARMOR_SLOTS: dict[str, tuple[str, ...]] = {
    "body": ("plate mail", "splint mail", "banded mail", "mithril-coat",
             "chain mail", "scale mail", "studded leather armor", "ring mail",
             "leather armor", "leather jacket"),
    "shield": ("small shield", "red-eyed shield", "white-handed shield",
               "large round shield", "large shield", "orcish shield",
               "Uruk-hai shield", "dwarvish roundshield"),
    "helm": ("iron skull cap", "hard hat", "orcish helm", "dwarvish iron helm"),
    "boots": ("low boots", "walking shoes", "high boots", "jackboots",
              "iron shoes", "hard shoes"),
    "cloak": ("coarse mantelet", "hooded cloak", "orcish cloak",
              "dwarvish cloak", "leather cloak"),
}


def armor_slot(text: str) -> str | None:
    for slot, names in ARMOR_SLOTS.items():
        if any(n in text for n in names):
            return slot
    return None

DANGER = ("mumak", "soldier ant", "owlbear", "troll", "leocrotta",
          "cockatrice", "chickatrice", "soldier", "ettin", "minotaur",
          "giant mummy", "ogre lord", "ogre king", "wraith"[:0] or "xorn",
          "umber hulk", "energy vortex", "dwarf lord"[:0] or "werewolf")


def log(msg: str) -> None:
    print(msg, flush=True)


# ---------------------------------------------------------------- state


def load_state() -> dict[str, Any]:
    try:
        with open(STATE_FILE) as f:
            d: dict[str, Any] = json.load(f)
            return d
    except (OSError, ValueError):
        return {}


def save_state(st: dict[str, Any]) -> None:
    with open(STATE_FILE, "w") as f:
        json.dump(st, f)


# ---------------------------------------------------------------- prompts


def clear(game: Game, note: str = "") -> None:
    """Get back to the command prompt, answering surprises conservatively."""
    for _ in range(40):
        need = game.need
        if need is None:
            return
        if isinstance(need, KeyNeed) and need.kind == "command":
            return
        if isinstance(need, AckNeed):
            game.ack()
        elif isinstance(need, MenuNeed):
            if need.mode == "none":
                game.select([])
            else:
                log("  [menu cancelled] %s" % need.content[:60])
                game.cancel()
        elif isinstance(need, YnNeed):
            p = need.prompt
            log("  [yn] %s" % p)
            if "Really attack" in p:
                game.press("n")
            elif need.choices and "n" in need.choices:
                game.press("n")
            else:
                game.cancel()
        else:
            game.cancel()


def new_msgs(game: Game, cur: int) -> list[str]:
    return [m.text for m in game.log.since(cur)]


# ---------------------------------------------------------------- map


def grid(game: Game) -> list[str]:
    return game.obs.rows()


def is_door(game: Game, x: int, y: int) -> bool:
    if not (0 <= x < 80 and 0 <= y < 21):
        return False
    c = game.obs.cell(x, y)
    return c.char in "+|-" and c.color in ("brown", "yellow")


def passable(game: Game, x: int, y: int) -> bool:
    if not (0 <= x < 80 and 1 <= y < 21):
        return False
    c = game.obs.cell(x, y)
    ch = c.char
    if ch in "|-":
        return is_door(game, x, y)
    if ch == "+":
        return c.color in ("brown", "yellow") or True
    if ch in MONCH:
        return not (ch == "e" and c.color == "blue")
    return ch in WALK


def monsters(game: Game) -> list[tuple[int, int, str]]:
    out: list[tuple[int, int, str]] = []
    o = game.obs
    for y in range(1, 21):
        row = o.cells[y]
        for x in range(80):
            ch = row[x].char
            if ch in MONCH:
                f = o.fact(x, y)
                if f & (Fact.HERO | Fact.PET | Fact.STATUE):
                    continue
                if ch == "I":
                    continue
                out.append((x, y, ch))
    return out


def bfs(game: Game, start: tuple[int, int]) -> dict[tuple[int, int], int]:
    dist = {start: 0}
    q = deque([start])
    while q:
        p = q.popleft()
        d = dist[p]
        pdoor = is_door(game, *p)
        for (dx, dy) in DIRS:
            n = (p[0] + dx, p[1] + dy)
            if n in dist or not passable(game, *n):
                continue
            if dx and dy and (pdoor or is_door(game, *n)):
                continue
            dist[n] = d + 1
            q.append(n)
    return dist


# ---------------------------------------------------------------- inventory


def inventory(game: Game) -> list[tuple[str, str]]:
    clear(game)
    game.press("i")
    items: list[tuple[str, str]] = []
    if isinstance(game.need, MenuNeed):
        for r in game.menu_rows():
            if r.key is not None and r.selectable:
                items.append((chr(r.key), r.text))
        game.cancel()
    elif isinstance(game.need, AckNeed):
        for line in game.text().splitlines():
            if len(line) > 4 and line[1:4] == " - ":
                items.append((line[0], line[4:]))
    clear(game)
    return items


# ---------------------------------------------------------------- actions


class Bot:
    def __init__(self, game: Game) -> None:
        self.g = game
        self.st = load_state()
        self.events: list[str] = []
        self.start = time.time()
        self.lastkill: tuple[str, tuple[int, int], int] | None = None
        self.look_cache: dict[str, bool] = {}

    # ---------- bookkeeping
    @property
    def dl(self) -> int:
        return self.g.obs.stats.depth or 0

    @property
    def turn(self) -> int:
        return self.g.obs.stats.time or 0

    def lvl(self) -> dict[str, Any]:
        key = "%s:%d" % (self.st.get("branch", "D"), self.dl)
        levels: dict[str, Any] = self.st.setdefault("levels", {})
        d: dict[str, Any] = levels.setdefault(key, {"near": [], "bad": [],
                                                     "searched": {}})
        return d

    def save(self) -> None:
        save_state(self.st)

    def note(self, s: str) -> None:
        log("T%d D%d HP%s/%s XL%s: %s" % (self.turn, self.dl,
                                          self.g.obs.stats.hp,
                                          self.g.obs.stats.hp_max,
                                          self.g.obs.stats.xl, s))

    def mark_near(self) -> None:
        h = self.g.obs.hero
        if h is None:
            return
        d = self.lvl()
        near = set(tuple(p) for p in d["near"])
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                near.add((h[0] + dx, h[1] + dy))
        d["near"] = [list(p) for p in near]

    # ---------- survival
    def hp_frac(self) -> float:
        s = self.g.obs.stats
        if not s.hp or not s.hp_max:
            return 1.0
        return s.hp / s.hp_max

    def can_pray(self, margin: int = 900) -> bool:
        last = int(self.st.get("last_pray", -10000))
        if last < 0:
            return self.turn > 150
        return self.turn - last > margin

    def pray(self) -> str:
        g = self.g
        clear(g)
        m = g.mark()
        g.press("#")
        g.type("pray")
        if isinstance(g.need, YnNeed):
            g.press("y")
        clear(g)
        self.st["last_pray"] = self.turn
        self.save()
        t = g.since(m).text
        self.note("PRAYED: " + t.replace("\n", " | "))
        return t

    def low_hp(self) -> bool:
        s = self.g.obs.stats
        if not s.hp or not s.hp_max:
            return False
        return s.hp < 6 or s.hp * 7 < s.hp_max

    def eat_inventory(self) -> bool:
        g = self.g
        inv = inventory(g)
        for letter, text in inv:
            if any(w in text for w in FOOD_WORDS) and "corpse" not in text \
                    and "unpaid" not in text:
                clear(g)
                g.press("e")
                if isinstance(g.need, YnNeed) and "eat it" in g.need.prompt:
                    g.press("n")
                if isinstance(g.need, YnNeed) and g.need.letters is not None \
                        and letter in g.need.letters:
                    cur = g.log.cursor
                    g.press(letter)
                    clear(g)
                    self.note("ate %s: %s" % (text, " | ".join(new_msgs(g, cur))))
                    return True
                clear(g)
        return False

    def try_eat_corpse_here(self, want: str = "") -> bool:
        g = self.g
        clear(g)
        cur = g.log.cursor
        g.press("e")
        while isinstance(g.need, YnNeed) and "eat it?" in g.need.prompt:
            p = g.need.prompt.replace("partly eaten ", "")
            ok = any((" a %s corpse" % c) in p or (" an %s corpse" % c) in p
                     for c in SAFE_CORPSES if not want or c == want)
            if ok:
                g.press("y")
                clear(g)
                self.note("ate corpse: " + " | ".join(new_msgs(g, cur)))
                return True
            g.press("n")
        if isinstance(g.need, YnNeed):
            g.cancel()
        clear(g)
        return False

    def handle_hunger(self) -> None:
        h = self.g.obs.stats.hunger
        if h is None:
            return
        hs = str(h)
        if "Hungry" in hs or "Weak" in hs or "Faint" in hs:
            if ("Weak" in hs or "Faint" in hs):
                self.st["inv_check"] = -999
                if self.eat_inventory():
                    return
                if self.can_pray(600 if "Faint" in hs else 800):
                    self.pray()
                return
            if self.turn - int(self.st.get("inv_check", -999)) < 100:
                ate = False
            else:
                self.st["inv_check"] = self.turn
                ate = self.eat_inventory()
            if not ate:
                if "Weak" in hs or "Faint" in hs:
                    if self.can_pray():
                        self.pray()

    def rest(self, target: float = 0.7, limit: int = 300) -> None:
        g = self.g
        t0 = self.turn
        while self.hp_frac() < target and self.turn - t0 < limit:
            if self.adjacent_hostiles():
                return
            if monsters(g):
                # something in view; don't sit still unless it's far
                pass
            clear(g)
            hp0 = g.obs.stats.hp or 0
            g.count("s", 20)
            clear(g)
            if g.last is None or g.last.quiet:
                return
            if (g.obs.stats.hp or 0) < hp0 or self.low_hp():
                return

    # ---------- combat
    def adjacent_hostiles(self) -> list[tuple[int, int, str]]:
        h = self.g.obs.hero
        if h is None:
            return []
        out = []
        for (x, y, ch) in monsters(self.g):
            if max(abs(x - h[0]), abs(y - h[1])) == 1:
                out.append((x, y, ch))
        return out

    def fight(self) -> bool:
        """Attack one adjacent monster. Returns True if acted."""
        g = self.g
        h = g.obs.hero
        if h is None:
            return False
        recent = [m.text for m in g.log.last(6) if (m.turn or 0) >= self.turn - 1]
        hit_by = [t for t in recent if t.startswith("It ")
                  and any(w in t for w in (" hits", " bites", " stings", " touches",
                                           " butts", " kicks", " claws", " misses"))]
        if hit_by and not self.adjacent_hostiles() and self.st.get("unseen_t") != self.turn:
            self.st["unseen_t"] = self.turn
            n = int(self.st.get("blind_dir", 0)) % 8
            self.st["blind_dir"] = n + 1
            dd = list(DIRS.keys())[n]
            k = DIRS[dd]
            if g.obs.fact(h[0] + dd[0], h[1] + dd[1]) & Fact.PET or \
                    g.obs.cell(h[0] + dd[0], h[1] + dd[1]).char in "|-# ":
                g.press("s")
                clear(g)
                return True
            clear(g)
            cur = g.log.cursor
            g.press("F")
            g.press(k)
            clear(g)
            self.note("attacked by unseen (%s): F%s -> %s" % (
                hit_by[-1][:30], k, " | ".join(new_msgs(g, cur))[:80]))
            return True
        adj = self.adjacent_hostiles()
        for (dx, dy), k in DIRS.items():
            ix, iy = h[0] + dx, h[1] + dy
            if not (0 <= ix < 80 and 0 <= iy < 21):
                continue
            if g.obs.cell(ix, iy).char == "I":
                self.st["I_t"] = self.turn
                clear(g)
                cur = g.log.cursor
                g.press("F")
                g.press(k)
                clear(g)
                self.note("hit unseen: " + " | ".join(new_msgs(g, cur))[:120])
                return True
        peaceful = set((int(p[0]), int(p[1])) for p in self.st.get("peace", []))
        for (x, y, ch) in adj:
            col = g.obs.cell(x, y).color
            if ch == "e" and col == "blue":
                continue  # floating eye
            if (x, y) in peaceful:
                continue
            if not self.is_hostile(x, y, ch):
                continue
            dx, dy = x - h[0], y - h[1]
            cur = g.log.cursor
            g.press(DIRS[(dx, dy)])
            if isinstance(g.need, YnNeed) and "Really attack" in g.need.prompt:
                g.press("n")
                clear(g)
                pl = self.st.setdefault("peace", [])
                pl.append([x, y])
                self.st["peace"] = pl[-6:]
                continue
            clear(g)
            msgs = new_msgs(g, cur)
            for mm in msgs:
                if mm.startswith("You kill") or mm.startswith("You destroy"):
                    name = mm.split("the ", 1)[-1].rstrip("!.")
                    if mm.startswith("You kill") and name in SAFE_CORPSES:
                        self.lastkill = (name, (x, y), self.turn)
                    self.note(mm)
            return True
        return False

    def on_new_level(self) -> None:
        _on_new_level(self)

    # ---------- emergency
    def emergency(self) -> bool:
        """Handle low HP. Returns True if something was done."""
        g = self.g
        h = g.obs.hero
        frac = self.hp_frac()
        hostile = self.adjacent_hostiles()
        if self.low_hp():
            if self.can_pray(500):
                self.pray()
                return True
            if self.quaff_any():
                return True
            if h is not None and not hostile and self.dl > 1 and self.flee_up():
                return True
        if frac < 0.5 and len(hostile) >= 3 and \
                self.st.get("elb_t", -99) < self.turn - 8:
            self.engrave_elbereth()
            return True
        if frac < 0.35 and not self.can_pray(500):
            melee = [m for m in hostile if m[2] not in "@A"]
            if melee and self.st.get("elb_t", -99) < self.turn - 8:
                self.engrave_elbereth()
                return True
        if h is None:
            return False
        if self.st.get("danger_t", -99) >= self.turn - 3 and self.dl > 1 \
                and frac < 0.9 or (self.st.get("danger_t", -99) >= self.turn - 3
                                   and (g.obs.stats.xl or 1) < 10 and self.dl > 1):
            self.note("danger in view (%s): fleeing up" % self.st.get("danger_name"))
            self.st["danger_t"] = -99
            if self.flee_up():
                self.st["avoid_down_until"] = self.turn + 300
                return True
        if frac < 0.4 and not hostile:
            if self.visible_hostiles() or self.st.get("hurt_t", -99) >= self.turn - 2:
                if self.dl > 1 and self.flee_up():
                    return True
        return False

    def flee_up(self) -> bool:
        g = self.g
        clear(g)
        cur = g.log.cursor
        r = travel_to(g, "<")
        clear(g)
        if r.reason == "arrived" or (r.target is not None and g.obs.hero == r.target):
            d0 = self.dl
            g.press("<")
            clear(g)
            if self.dl < d0:
                self.note("fled upstairs: " + " | ".join(new_msgs(g, cur))[-150:])
                self.st["branch"] = self.st.get("branch", "D")
                return True
        return r.reason in ("stopped", "arrived")

    def quaff_any(self) -> bool:
        g = self.g
        if self.turn - int(self.st.get("quaff_check", -999)) < 20:
            return False
        self.st["quaff_check"] = self.turn
        for letter, text in inventory(g):
            if "potion" in text:
                clear(g)
                cur = g.log.cursor
                g.press("q")
                if isinstance(g.need, YnNeed) and "drink from" in g.need.prompt:
                    g.press("n")
                if isinstance(g.need, YnNeed) and g.need.letters is not None \
                        and letter in g.need.letters:
                    g.press(letter)
                clear(g)
                self.note("quaffed %s: %s" % (text, " | ".join(new_msgs(g, cur))))
                return True
        return False

    def visible_hostiles(self, maxd: int = 7) -> list[tuple[int, int, str]]:
        g = self.g
        h = g.obs.hero
        if h is None:
            return []
        out = []
        for (x, y, ch) in monsters(g):
            d = max(abs(x - h[0]), abs(y - h[1]))
            if d <= maxd and self.is_hostile(x, y, ch):
                out.append((x, y, ch))
        return out

    def is_hostile(self, x: int, y: int, ch: str) -> bool:
        key = "%d,%d,%s,%d" % (x, y, ch, self.turn)
        if key in self.look_cache:
            return self.look_cache[key]
        r = look(self.g, x, y)
        clear(self.g)
        t = r.text.strip().splitlines()[-1] if r.text.strip() else ""
        if "(" in t:
            t = t[t.index("(") + 1:]
        if any(d in t for d in DANGER) and "peaceful" not in t:
            self.st["danger_t"] = self.turn
            self.st["danger_name"] = t[:40]
        bad = ("peaceful" in t or "tame" in t or "floating eye" in t
               or "mold" in t or "gas spore" in t or "shopkeeper" in t
               or "statue" in t or "remembered" in t)
        self.look_cache[key] = not bad
        return not bad

    def step_toward(self, tx: int, ty: int) -> bool:
        g = self.g
        h = g.obs.hero
        if h is None:
            return False
        dist = bfs(g, (tx, ty))
        best: tuple[int, tuple[int, int]] | None = None
        for (dx, dy) in DIRS:
            n = (h[0] + dx, h[1] + dy)
            if n not in dist:
                continue
            if dx and dy and (is_door(g, *h) or is_door(g, *n)):
                continue
            if n != (tx, ty) and g.obs.cell(*n).char in MONCH:
                continue
            if best is None or dist[n] < best[0]:
                best = (dist[n], n)
        if best is None:
            return False
        dx, dy = best[1][0] - h[0], best[1][1] - h[1]
        clear(g)
        g.press(DIRS[(dx, dy)])
        if isinstance(g.need, YnNeed):
            g.press("n")
        clear(g)
        return g.last is not None and g.last.took_time is True

    def engage(self) -> bool:
        """Close in on the nearest visible hostile."""
        g = self.g
        h = g.obs.hero
        if h is None:
            return False
        if self.hp_frac() < 0.5:
            return False
        vis = self.visible_hostiles(6)
        if not vis:
            return False
        vis.sort(key=lambda m: max(abs(m[0] - h[0]), abs(m[1] - h[1])))
        x, y, ch = vis[0]
        return self.step_toward(x, y)

    def engrave_elbereth(self) -> None:
        g = self.g
        clear(g)
        cur = g.log.cursor
        g.press("E")
        if isinstance(g.need, YnNeed) and g.need.letters is not None:
            g.press("-")
        # possible: "Do you want to add to the current engraving?"
        for _ in range(4):
            if isinstance(g.need, YnNeed):
                if "add to" in g.need.prompt:
                    g.press("n")
                elif "erase" in g.need.prompt.lower():
                    g.press("y")
                else:
                    g.press("n")
            elif isinstance(g.need, AckNeed):
                g.ack()
            else:
                break
        if isinstance(g.need, LineNeed):
            g.type("Elbereth")
        clear(g)
        self.st["elb_t"] = self.turn
        self.st["elb_pos"] = list(g.obs.hero or (0, 0))
        self.st["elb_dl"] = self.dl
        self.note("Elbereth: " + " | ".join(new_msgs(g, cur)))

    # ---------- explore
    def frontier(self) -> tuple[int, int] | None:
        g = self.g
        h = g.obs.hero
        if h is None:
            return None
        d = self.lvl()
        near = set(tuple(p) for p in d["near"])
        bad = set(tuple(p) for p in d["bad"])
        dist = bfs(g, h)
        rows = grid(g)
        best: tuple[int, tuple[int, int]] | None = None
        for (p, dd) in dist.items():
            if dd == 0 or p in bad:
                continue
            x, y = p
            if rows[y][x] == "^":
                continue
            for (dx, dy) in DIRS:
                nx, ny = x + dx, y + dy
                if not (0 <= nx < 80 and 1 <= ny < 21):
                    continue
                if rows[ny][nx] == " " and (nx, ny) not in near:
                    if best is None or dd < best[0]:
                        best = (dd, p)
                    break
        return best[1] if best else None

    def goto(self, x: int, y: int) -> str:
        g = self.g
        clear(g)
        h0 = g.obs.hero
        cur = g.log.cursor
        r = travel(g, x, y)
        clear(g)
        self.mark_near()
        if r.reason != "arrived" and g.obs.hero == h0:
            k = "%d,%d" % (x, y)
            fails: dict[str, int] = self.lvl().setdefault("fails", {})
            fails[k] = fails.get(k, 0) + 1
            if fails[k] >= 2:
                self.lvl()["bad"].append([x, y])
                hx, hy = g.obs.hero or (0, 0)
                rows = g.obs.rows()
                self.note("giving up on %s from %s: %s" % (k, (hx, hy), " | ".join(new_msgs(g, cur))[-200:]))
                if fails[k] == 2 and len(self.lvl()["bad"]) < 4:
                    for yy in range(max(1, hy - 2), min(21, hy + 3)):
                        log("      %2d %s" % (yy, rows[yy][max(0, hx - 6):hx + 7]))
            return "no_progress"
        return r.reason

    def search_spot(self) -> tuple[int, int] | None:
        """Pick a dead end or wall-adjacent spot not yet searched much."""
        g = self.g
        h = g.obs.hero
        if h is None:
            return None
        d = self.lvl()
        searched: dict[str, int] = d["searched"]
        bad = set((int(p[0]), int(p[1])) for p in d["bad"])
        dist = bfs(g, h)
        rows = grid(g)
        best: tuple[float, tuple[int, int]] | None = None
        for (p, dd) in dist.items():
            x, y = p
            ch = rows[y][x]
            if (ch not in ".#" and not is_door(g, x, y)) or p in bad:
                continue
            nb = sum(1 for (dx, dy) in DIRS if passable(g, x + dx, y + dy))
            blanks = sum(1 for (dx, dy) in DIRS
                         if 0 <= y + dy < 21 and 0 <= x + dx < 80
                         and rows[y + dy][x + dx] in " |-")
            if (ch == "#" and nb <= 1) or is_door(g, x, y):
                score = 0.0
            elif blanks >= 3:
                score = 5.0
            else:
                continue
            n = searched.get("%d,%d" % p, 0)
            if n >= 30:
                continue
            score += dd * 0.3 + n * 2
            if best is None or score < best[0]:
                best = (score, p)
        return best[1] if best else None

    def zap_eye(self) -> bool:
        """Throw the dagger at a floating eye in a straight line (<= 6)."""
        g = self.g
        h = g.obs.hero
        if h is None:
            return False
        dagger = self.st.get("dagger_letter", "b")
        for (x, y, ch) in monsters(g):
            if ch != "e" or g.obs.cell(x, y).color != "blue":
                continue
            dx, dy = x - h[0], y - h[1]
            n = max(abs(dx), abs(dy))
            if n != 1:
                continue
            line = {(h[0] + dx * i, h[1] + dy * i) for i in range(1, 9)}
            if any(ch2 == "e" and g.obs.cell(x2, y2).color != "blue"
                   and (x2, y2) in line for (x2, y2, ch2) in monsters(g)):
                continue
            if not (dx == 0 or dy == 0 or abs(dx) == abs(dy)):
                continue
            sx, sy = (dx > 0) - (dx < 0), (dy > 0) - (dy < 0)
            inv = inventory(g)
            letters = [l for l, t in inv if ("dart" in t or "dagger" in t)
                       and "(weapon in" not in t and "(wielded" not in t]
            if not letters:
                return False
            clear(g)
            cur = g.log.cursor
            g.press("t")
            if isinstance(g.need, YnNeed) and g.need.letters is not None:
                g.press(letters[0])
            if isinstance(g.need, YnNeed):
                g.press("y")
            if isinstance(g.need, KeyNeed) and g.need.kind == "direction":
                g.press(DIRS[(sx, sy)])
            clear(g)
            self.st["want_pickup"] = True
            self.note("threw at floating eye: " + " | ".join(new_msgs(g, cur)))
            return True
        return False

    def pickup_weapons(self) -> bool:
        """If standing on a ')' after throwing, pick up daggers/spears."""
        g = self.g
        if not self.st.get("want_pickup"):
            return False
        clear(g)
        cur = g.log.cursor
        g.press(",")
        got = False
        if isinstance(g.need, MenuNeed):
            rows = [r for r in g.menu_rows() if r.selectable and
                    ("dagger" in r.text or "spear" in r.text)]
            if rows:
                g.select(rows)
                got = True
            else:
                g.cancel()
        clear(g)
        ms = " | ".join(new_msgs(g, cur))
        if "dagger" in ms or "spear" in ms or got:
            self.note("pickup: " + ms)
            if not any(("dagger" in t) for _, t in inventory(g)):
                return True
            self.st["want_pickup"] = False
            return True
        return False

    def check_food(self) -> bool:
        """Visit nearby '%' squares once and pick up real food."""
        g = self.g
        h = g.obs.hero
        if h is None:
            return False
        lv = self.lvl()
        seen = set((int(p[0]), int(p[1])) for p in lv.setdefault("food_seen", []))
        dist = bfs(g, h)
        cands = [(d, p) for p, d in dist.items() if d <= 10 and p not in seen
                 and g.obs.cell(*p).char == "%"]
        if not cands:
            return False
        cands.sort()
        p = cands[0][1]
        t = look(g, *p).text
        clear(g)
        if not any(w in t for w in FOOD_WORDS) or "corpse" in t \
                or "for sale" in t or self.in_shop():
            lv["food_seen"].append(list(p))
            return False
        tries: dict[str, int] = lv.setdefault("food_tries", {})
        k = "%d,%d" % p
        tries[k] = tries.get(k, 0) + 1
        if tries[k] >= 4:
            lv["food_seen"].append(list(p))
        self.note("going for food at %s: %s" % (p, t.replace("\n", " ")[-80:]))
        if self.goto(*p) != "arrived":
            return True
        lv["food_seen"].append(list(p))
        clear(g)
        cur = g.log.cursor
        g.press(",")
        if isinstance(g.need, MenuNeed):
            rows = [r for r in g.menu_rows() if r.selectable and
                    any(w in r.text for w in FOOD_WORDS) and "corpse" not in r.text]
            if rows:
                g.select(rows)
            else:
                g.cancel()
        elif isinstance(g.need, YnNeed):
            pr = g.need.prompt
            if any(w in pr for w in FOOD_WORDS) and "corpse" not in pr:
                g.press("y")
            else:
                g.press("n")
        clear(g)
        ms = new_msgs(g, cur)
        if any(" - " in m for m in ms):
            self.note("food pickup: " + " | ".join(ms))
        if any("unpaid" in m for m in ms):
            for letter, text in inventory(g):
                if "unpaid" in text:
                    g.press("d")
                    g.press(letter)
                    clear(g)
                    self.note("dropped unpaid " + text)
        return True

    def check_armor(self) -> bool:
        """Visit nearby '[' squares; pick up and wear armor for empty slots."""
        g = self.g
        h = g.obs.hero
        if h is None:
            return False
        lv = self.lvl()
        seen = set((int(p[0]), int(p[1])) for p in lv.setdefault("armor_seen", []))
        dist = bfs(g, h)
        cands = [(d, p) for p, d in dist.items() if d <= 12 and p not in seen
                 and g.obs.cell(*p).char == "["]
        if not cands:
            return False
        cands.sort()
        p = cands[0][1]
        t = look(g, *p).text
        clear(g)
        worn = self.st.get("worn_slots")
        if worn is None or self.st.get("worn_t", -999) < self.turn - 300:
            worn = [armor_slot(x) for _, x in inventory(g)
                    if "(being worn)" in x]
            if any("small shield" in x and "being worn" in x for _, x in inventory(g)):
                worn.append("shield")
            self.st["worn_slots"] = worn
            self.st["worn_t"] = self.turn
        slot = armor_slot(t)
        if slot is None or slot in worn or "for sale" in t or self.in_shop():
            lv["armor_seen"].append(list(p))
            return False
        tries: dict[str, int] = lv.setdefault("armor_tries", {})
        k = "%d,%d" % p
        tries[k] = tries.get(k, 0) + 1
        if tries[k] >= 4:
            lv["armor_seen"].append(list(p))
        self.note("going for armor at %s: %s" % (p, t.replace("\n", " ")[-80:]))
        if self.goto(*p) != "arrived":
            return True
        lv["armor_seen"].append(list(p))
        clear(g)
        cur = g.log.cursor
        g.press(",")
        if isinstance(g.need, MenuNeed):
            rows = [r for r in g.menu_rows() if r.selectable and
                    armor_slot(r.text) == slot]
            if rows:
                g.select(rows[:1])
            else:
                g.cancel()
        elif isinstance(g.need, YnNeed):
            g.press("y" if armor_slot(g.need.prompt) == slot else "n")
        clear(g)
        ms = new_msgs(g, cur)
        letter = None
        for m in ms:
            if len(m) > 4 and m[1:4] == " - " and armor_slot(m) == slot:
                letter = m[0]
        if letter is None:
            self.note("armor pickup failed: " + " | ".join(ms)[-120:])
            return True
        if "unpaid" in " ".join(ms):
            g.press("d")
            g.press(letter)
            clear(g)
            return True
        cur = g.log.cursor
        g.press("W")
        if isinstance(g.need, YnNeed) and g.need.letters is not None \
                and letter in g.need.letters:
            g.press(letter)
        clear(g)
        self.note("wear %s: %s" % (slot, " | ".join(new_msgs(g, cur))[-160:]))
        self.st["worn_t"] = -999
        return True

    def check_missiles(self) -> bool:
        g = self.g
        h = g.obs.hero
        if h is None:
            return False
        lv = self.lvl()
        seen = set((int(p[0]), int(p[1])) for p in lv.setdefault("miss_seen", []))
        dist = bfs(g, h)
        cands = [(d, p) for p, d in dist.items() if d <= 10 and p not in seen
                 and g.obs.cell(*p).char == ")"]
        if not cands:
            return False
        cands.sort()
        p = cands[0][1]
        t = look(g, *p).text
        clear(g)
        if not ("dagger" in t or "dart" in t) or "for sale" in t or self.in_shop():
            lv["miss_seen"].append(list(p))
            return False
        tries: dict[str, int] = lv.setdefault("miss_tries", {})
        k = "%d,%d" % p
        tries[k] = tries.get(k, 0) + 1
        if tries[k] >= 4:
            lv["miss_seen"].append(list(p))
        if self.goto(*p) != "arrived":
            return True
        lv["miss_seen"].append(list(p))
        clear(g)
        cur = g.log.cursor
        g.press(",")
        if isinstance(g.need, MenuNeed):
            rows = [r for r in g.menu_rows() if r.selectable and
                    ("dagger" in r.text or "dart" in r.text)]
            if rows:
                g.select(rows)
            else:
                g.cancel()
        elif isinstance(g.need, YnNeed):
            pr = g.need.prompt
            g.press("y" if ("dagger" in pr or "dart" in pr) else "n")
        clear(g)
        ms = new_msgs(g, cur)
        self.note("missiles: " + " | ".join(ms)[-120:])
        if "unpaid" in " ".join(ms):
            for letter, text in inventory(g):
                if "unpaid" in text:
                    g.press("d")
                    g.press(letter)
                    clear(g)
        return True

    def in_shop(self) -> bool:
        g = self.g
        for m in g.log.last(40):
            if "Welcome to" in m.text or "welcome to" in m.text:
                if self.turn - (m.turn or 0) < 200:
                    return True
        for (x, y, ch) in monsters(g):
            if ch == "@":
                t = look(g, x, y).text
                clear(g)
                if "peaceful" in t and "watchman" not in t and "priest" not in t:
                    return True
        return False

    def rewield(self) -> None:
        g = self.g
        inv = inventory(g)
        if any("(weapon in" in t for _, t in inv):
            return
        sp = [l for l, t in inv if "spear" in t] or [l for l, t in inv if "dagger" in t]
        if sp:
            clear(g)
            cur = g.log.cursor
            g.press("w")
            if isinstance(g.need, YnNeed):
                g.press(sp[0])
            if isinstance(g.need, YnNeed) and "instead" in g.need.prompt:
                g.press("y")
            clear(g)
            self.note("wield: " + " | ".join(new_msgs(g, cur)))

    def lure_eye(self) -> bool:
        """A floating eye is adjacent and we cannot throw: walk away and wait
        so it drifts out of the doorway/corridor into open floor."""
        g = self.g
        h = g.obs.hero
        if h is None:
            return False
        eyes = [(x, y) for (x, y, ch) in monsters(g) if ch == "e"
                and g.obs.cell(x, y).color == "blue"
                and max(abs(x - h[0]), abs(y - h[1])) <= 1]
        if not eyes:
            return False
        if self.turn - int(self.st.get("lure_t", -999)) < 60:
            return False
        self.st["lure_t"] = self.turn
        ex, ey = eyes[0]
        dist = bfs(g, h)
        best: tuple[int, tuple[int, int]] | None = None
        for p, d in dist.items():
            if d > 20:
                continue
            far = max(abs(p[0] - ex), abs(p[1] - ey))
            if best is None or far > best[0]:
                best = (far, p)
        if best is None or best[0] < 4:
            return False
        self.note("luring floating eye at %s: retreat to %s" % ((ex, ey), best[1]))
        self.goto(*best[1])
        clear(g)
        for _ in range(4):
            if self.adjacent_hostiles():
                break
            g.count("s", 20)
            clear(g)
        return True

    def push_boulder(self) -> bool:
        """Try pushing a reachable boulder once (per boulder and side)."""
        g = self.g
        h = g.obs.hero
        if h is None:
            return False
        lv = self.lvl()
        tried = set(lv.setdefault("pushed", []))
        dist = bfs(g, h)
        opts: list[tuple[int, tuple[int, int], tuple[int, int]]] = []
        for (bx, by) in g.obs.find("`") + g.obs.find("0"):
            for (dx, dy) in DIRS:
                p = (bx - dx, by - dy)
                key = "%d,%d,%d,%d" % (bx, by, dx, dy)
                if p in dist and key not in tried:
                    opts.append((dist[p], p, (dx, dy)))
        if not opts:
            return False
        opts.sort()
        d, p, (dx, dy) = opts[0]
        bx, by = p[0] + dx, p[1] + dy
        lv["pushed"].append("%d,%d,%d,%d" % (bx, by, dx, dy))
        if g.obs.hero != p and self.goto(*p) != "arrived":
            return True
        cur = g.log.cursor
        for _ in range(8):
            h0 = g.obs.hero
            clear(g)
            g.press(DIRS[(dx, dy)])
            if isinstance(g.need, YnNeed):
                g.cancel()
            clear(g)
            if g.obs.hero == h0 or self.adjacent_hostiles():
                break
        self.mark_near()
        self.note("pushed boulder %s dir %s: %s" % ((bx, by), (dx, dy),
                                                   " | ".join(new_msgs(g, cur))[-120:]))
        return True

    def kick_adjacent_door(self) -> bool:
        g = self.g
        h = g.obs.hero
        if h is None:
            return False
        for (dx, dy), k in DIRS.items():
            if dx and dy:
                continue
            x, y = h[0] + dx, h[1] + dy
            if not (0 <= x < 80 and 0 <= y < 21):
                continue
            if g.obs.cell(x, y).char == "+" and is_door(g, x, y):
                cur = g.log.cursor
                for _ in range(10):
                    c0 = g.log.cursor
                    g.press("o")
                    if isinstance(g.need, KeyNeed) and g.need.kind == "direction":
                        g.press(k)
                    clear(g)
                    if "resists" not in " ".join(new_msgs(g, c0)):
                        break
                    if self.adjacent_hostiles():
                        break
                ms = " ".join(new_msgs(g, cur))
                if "locked" in ms:
                    for _ in range(12):
                        clear(g)
                        g.press("^D")
                        if isinstance(g.need, KeyNeed) and g.need.kind == "direction":
                            g.press(k)
                        clear(g)
                        if g.obs.cell(x, y).char != "+":
                            break
                        if self.adjacent_hostiles():
                            break
                self.note("door at %d,%d: %s" % (x, y, ms))
                return True
        return False


def capture(game: Game, key: str) -> str:
    """Press a key (an info command) and return any window text shown."""
    clear(game)
    cur = game.log.cursor
    game.press(key)
    out: list[str] = []
    for _ in range(10):
        need = game.need
        if isinstance(need, AckNeed):
            out.append(game.text())
            game.ack()
        elif isinstance(need, MenuNeed):
            out.append("\n".join(r.text for r in game.menu_rows()))
            if need.mode == "none":
                game.select([])
            else:
                game.cancel()
        else:
            break
    clear(game)
    return "\n".join(new_msgs(game, cur) + out)


def _on_new_level(self: Bot) -> None:
    ov = capture(self.g, "^O")
    self.st["branch"] = "M" if _in_mines(ov) else "D"
    self.note("new level, branch %s" % self.st["branch"])
    self.save()


def _in_mines(ov: str) -> bool:
    # find the section containing the 'you are here' marker
    sect = ""
    for line in ov.splitlines():
        if line and not line.startswith(" "):
            sect = line
        if "you are here" in line.lower():
            return "Mines" in sect
    return False

