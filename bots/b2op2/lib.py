"""op2 helpers shared by all scripts: prompt settling, map reading, movement,
exploration, fighting, eating, praying.  State persists in state.json."""
from __future__ import annotations

import json
import os
import re
from collections import deque
from typing import Any, Callable

from nhsdk import AckNeed, Game, KeyNeed, LineNeed, MenuNeed, PositionNeed, YnNeed

HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HERE, "state.json")

DIRS: dict[tuple[int, int], str] = {
    (-1, 0): "h", (1, 0): "l", (0, -1): "k", (0, 1): "j",
    (-1, -1): "y", (1, -1): "u", (-1, 1): "b", (1, 1): "n",
}
ITEMS = set(')[%?!/=*("$`')
MONCH = set("@&;:'~I")
# monsters we will happily eat when hungry
SAFE_CORPSES = ("newt", "jackal", "sewer rat", "grid bug", "gnome",
                "gnome lord", "gnome king", "dwarf", "dwarf lord", "hobbit",
                "fox", "coyote", "giant rat", "goblin", "hill orc",
                "Mordor orc", "Uruk-hai", "orc shaman", "pony", "rothe",
                "gecko", "iguana", "lichen", "dingo", "jackal",
                "giant beetle", "homunculus", "hobgoblin", "large dog",
                "wolf", "horse", "bugbear", "dog",
                "lizard", "baby crocodile", "giant ant", "rock piercer")
FOODS = ("food ration", "cram ration", "lembas", "pancake", "fortune cookie",
         "apple", "orange", "banana", "carrot", "melon", "candy bar",
         "cream pie", "slime mold", "K-ration", "C-ration", "lichen corpse",
         "lizard corpse", "kelp frond", "eucalyptus", "pear", "meatball",
         "meat stick", "huge chunk of meat", "egg", "tortilla")

Log = Callable[[str], None]


def default_log(s: str) -> None:
    print(s, flush=True)


class S:
    """Per-run mutable state, backed by state.json."""

    def __init__(self) -> None:
        self.d: dict[str, Any] = {"levels": {}, "last_pray": -2000, "seen_e": 0}
        if os.path.exists(STATE):
            with open(STATE) as f:
                self.d.update(json.load(f))

    def save(self) -> None:
        with open(STATE, "w") as f:
            json.dump(self.d, f)

    def level(self, dl: str) -> dict[str, Any]:
        lv: dict[str, Any] = self.d["levels"].setdefault(
            dl, {"visited": [], "down": None, "up": None, "searched": {},
                 "peaceful": []})
        return lv


# ------------------------------------------------------------------ reading

def turn(g: Game) -> int:
    t = g.obs.status_text("time")
    return int(t) if t and t.isdigit() else 0


def hp(g: Game) -> tuple[int, int]:
    a = g.obs.status_text("hitpoints") or "0"
    b = g.obs.status_text("hitpoints-max") or "1"
    return int(a), int(b)


def dlvl(g: Game) -> str:
    return (g.obs.status_text("dungeon-level") or "?").strip()


def depth(g: Game) -> int:
    m = re.search(r"(\d+)", dlvl(g))
    return int(m.group(1)) if m else 0


def xl(g: Game) -> int:
    t = g.obs.status_text("experience-level") or "1"
    m = re.search(r"(\d+)", t)
    return int(m.group(1)) if m else 1


def hunger(g: Game) -> str:
    return (g.obs.status_text("hunger") or "").strip()


def hero(g: Game) -> tuple[int, int]:
    c = g.obs.cursor
    if c is not None:
        return c
    f = g.obs.find("@")
    return f[0] if f else (0, 0)


def new_messages(g: Game, st: S) -> list[str]:
    out = []
    for m in g.obs.messages:
        if m.e > st.d["seen_e"]:
            st.d["seen_e"] = m.e
            out.append(m.text)
    return out


# ------------------------------------------------------------------ prompts

RECENT: list[str] = []
ALLOW_AVOID = [False]


class Stop(Exception):
    pass


def settle(g: Game, st: S, log: Log = default_log) -> list[str]:
    """Ack text windows and --More--, escape stray menus.  Returns messages."""
    msgs: list[str] = []
    for _ in range(60):
        msgs += new_messages(g, st)
        n = g.need
        if n is None:
            raise Stop("episode closed")
        if isinstance(n, AckNeed):
            t = g.text()
            if t.strip():
                msgs.append(t)
            g.ack()
            continue
        if isinstance(n, MenuNeed):
            t = g.text()
            log("[stray menu escaped] " + t[:200].replace("\n", " | "))
            g.cancel()
            continue
        if isinstance(n, LineNeed):
            log("[stray line prompt escaped] " + n.prompt)
            g.cancel()
            continue
        if isinstance(n, PositionNeed):
            log("[stray position prompt escaped] " + n.prompt)
            g.cancel()
            continue
        if isinstance(n, YnNeed):
            p = n.prompt
            if "Really attack" in p:
                g.press("n")
                msgs.append("[declined: " + p + "]")
                continue
            if "Really step into that web" in p:
                g.press("y")
                continue
            if "Continue eating" in p:
                g.press("n")
                continue
            if "Are you sure you want to pray" in p:
                g.press("y")
                continue
            if "eat it?" in p or "eat one?" in p:
                g.press("n")
                continue
            log("[stray yn escaped] " + p)
            g.cancel()
            continue
        if isinstance(n, KeyNeed) and n.kind != "command":
            log("[stray key prompt escaped] %s %s" % (n.kind, n.prompt))
            g.cancel()
            continue
        break
    for m in msgs:
        log("  > " + m.replace("\n", " | ")[:300])
    RECENT.extend(msgs)
    return msgs


# ------------------------------------------------------------------ map

def grid(g: Game) -> list[str]:
    return g.obs.rows()


def is_door(g: Game, x: int, y: int) -> bool:
    c = g.obs.cell(x, y)
    return c.char in "|-+" and c.color == "brown"


def is_monster(g: Game, x: int, y: int) -> bool:
    if not (0 <= x < 80 and 0 <= y < 21):
        return False
    c = g.obs.cell(x, y)
    if c.inverse:  # pet
        return False
    if (x, y) == hero(g) or (x, y) in STATUES:
        return False
    return c.char.isalpha() or c.char in MONCH


def is_avoid(g: Game, x: int, y: int) -> bool:
    """Monsters never to melee: floating eyes/spheres, molds, jellies."""
    if not (0 <= x < 80 and 0 <= y < 21):
        return False
    c = g.obs.cell(x, y)
    if c.inverse:
        return False
    if c.char in "ej":
        return True
    if c.char == "F" and c.color == "green":  # green mold: 4d6 acid passive
        return True
    return False


def passable(g: Game, x: int, y: int) -> bool:
    c = g.obs.cell(x, y)
    ch = c.char
    if ch in ".<>{_":
        return True
    if ch == "#":
        return c.color not in ("green", "cyan")  # trees, iron bars
    if ch in "|-":
        return c.color == "brown"  # open door
    if ch == "+":
        return c.color == "brown"  # closed door (we open it)
    if ch in ITEMS:
        return True
    if c.inverse:
        return True
    if (x, y) in STATUES:
        return False
    if ch.isalpha() or ch in MONCH:
        return ALLOW_AVOID[0] or not is_avoid(g, x, y)
    return False


def neighbors(x: int, y: int) -> list[tuple[int, int]]:
    out = []
    for dx, dy in DIRS:
        nx, ny = x + dx, y + dy
        if 1 <= nx < 80 and 0 <= ny < 21:
            out.append((nx, ny))
    return out


def is_wall(g: Game, x: int, y: int) -> bool:
    if not (0 <= x < 80 and 0 <= y < 21):
        return False
    c = g.obs.cell(x, y)
    return c.char in "|-" and c.color != "brown"


def is_doorway(g: Game, x: int, y: int) -> bool:
    if is_door(g, x, y):
        return True
    return ((is_wall(g, x - 1, y) and is_wall(g, x + 1, y))
            or (is_wall(g, x, y - 1) and is_wall(g, x, y + 1)))


BAD_EDGES: set[tuple[tuple[int, int], tuple[int, int]]] = set()


def can_step(g: Game, a: tuple[int, int], b: tuple[int, int]) -> bool:
    dx, dy = b[0] - a[0], b[1] - a[1]
    if (a, b) in BAD_EDGES:
        return False
    if dx and dy:
        if is_doorway(g, *a) or is_doorway(g, *b):
            return False
    return True


def bfs(g: Game, start: tuple[int, int], goal: Callable[[int, int], bool],
        blocked: set[tuple[int, int]]) -> list[tuple[int, int]] | None:
    prev: dict[tuple[int, int], tuple[int, int] | None] = {start: None}
    q = deque([start])
    while q:
        cur = q.popleft()
        if cur != start and goal(*cur):
            path = [cur]
            p = prev[cur]
            while p is not None and p != start:
                path.append(p)
                p = prev[p]
            path.reverse()
            return path
        for nb in neighbors(*cur):
            if nb in prev or nb in blocked:
                continue
            if not passable(g, *nb) and not goal(*nb):
                continue
            if not can_step(g, cur, nb):
                continue
            prev[nb] = cur
            q.append(nb)
    return None


# ------------------------------------------------------------------ actions

def cmd(g: Game, st: S, keys: str, log: Log = default_log) -> list[str]:
    msgs = settle(g, st, log)
    for k in keys:
        if g.need is None:
            break
        g.press(k)
    return msgs + settle(g, st, log)


def step(g: Game, st: S, d: tuple[int, int], log: Log = default_log) -> list[str]:
    return cmd(g, st, DIRS[d], log)


def fight(g: Game, st: S, d: tuple[int, int], log: Log = default_log) -> list[str]:
    settle(g, st, log)
    g.press("F")
    g.press(DIRS[d])
    return settle(g, st, log)


def can_pray(g: Game, st: S) -> bool:
    t = turn(g)
    return t > 300 and t - int(st.d["last_pray"]) > 1000


def pray(g: Game, st: S, log: Log = default_log) -> list[str]:
    settle(g, st, log)
    prev = st.d["last_pray"]
    st.d["last_pray"] = turn(g)
    g.press("#")
    if isinstance(g.need, LineNeed):
        g.type("pray")
    out = settle(g, st, log)
    if any("displeased" in m for m in out):
        st.d["last_pray"] = prev
    st.save()
    return out


def engrave_elbereth(g: Game, st: S, log: Log = default_log) -> list[str]:
    settle(g, st, log)
    g.press("E")
    n = g.need
    if isinstance(n, YnNeed):
        g.press("-")
    else:
        return settle(g, st, log)
    for _ in range(6):
        n = g.need
        if isinstance(n, AckNeed):
            g.ack()
        elif isinstance(n, YnNeed):
            # "Do you want to add to the current engraving?" -> n (erase+write)
            g.press("n")
        elif isinstance(n, LineNeed):
            g.type("Elbereth")
            break
        else:
            break
    return settle(g, st, log)


def eat_food(g: Game, st: S, log: Log = default_log) -> bool:
    """Eat something edible from inventory (not corpses on floor)."""
    settle(g, st, log)
    g.press("e")
    n = g.need
    if isinstance(n, YnNeed) and "here" in n.prompt:
        g.press("n")
        n = g.need
    if isinstance(n, YnNeed):
        m = re.search(r"\[([^\]]*)\]", n.prompt)
        letters = m.group(1) if m else ""
        letters = letters.split(" or")[0]
        cands = [c for c in letters if c.isalpha()]
        if cands:
            g.press(cands[0])
            settle(g, st, log)
            return True
        g.cancel()
    settle(g, st, log)
    return False


def eat_corpse_here(g: Game, st: S, log: Log = default_log) -> bool:
    settle(g, st, log)
    g.press("e")
    ate = False
    for _ in range(6):
        n = g.need
        if isinstance(n, YnNeed) and "corpse" in n.prompt and "eat" in n.prompt:
            ok = any(("%s corpse" % s) in n.prompt for s in SAFE_CORPSES)
            g.press("y" if ok and not ate else "n")
            ate = ate or ok
            if ok:
                break
        elif isinstance(n, YnNeed) and "eat" in n.prompt:
            g.cancel()  # "What do you want to eat?" from pack
            break
        else:
            break
    settle(g, st, log)
    return ate


def farlook(g: Game, st: S, x: int, y: int, log: Log = default_log) -> str:
    """Describe square (x, y) with ';'.  Returns the description text."""
    settle(g, st, log)
    g.press(";")
    out: list[str] = []
    for _ in range(8):
        n = g.need
        if isinstance(n, MenuNeed):  # first-use tip window
            g.select([])
        elif isinstance(n, PositionNeed):
            g.position(x, y)
            out += [m.text for m in g.obs.messages]
            st.d["seen_e"] = max([st.d["seen_e"]] + [m.e for m in g.obs.messages])
        elif isinstance(n, AckNeed):
            out.append(g.text())
            g.ack()
        elif isinstance(n, YnNeed):
            g.cancel()
        else:
            break
    out += [m.text for m in g.obs.messages if m.e > st.d["seen_e"]]
    new_messages(g, st)
    return " ".join(out)


AVOID_NAMES = ("floating eye", "gas spore", "blue jelly", "spotted jelly",
               "ochre jelly", "green mold")
_CLS: dict[tuple[int, int, str, int], str] = {}
STATUES: set[tuple[int, int]] = set()


def classify(g: Game, st: S, x: int, y: int, log: Log = default_log) -> str:
    """'pet', 'peaceful', 'avoid', 'hostile' for the monster at (x, y)."""
    c = g.obs.cell(x, y)
    if c.inverse:
        return "pet"
    key = (x, y, c.char, turn(g))
    if key in _CLS:
        return _CLS[key]
    t = farlook(g, st, x, y, log)
    if "statue" in t:
        r = "statue"
        STATUES.add((x, y))
    elif "tame" in t:
        r = "pet"
    elif "peaceful" in t:
        r = "peaceful"
    elif any(n in t for n in AVOID_NAMES):
        r = "avoid"
    else:
        r = "hostile"
    desc = t.replace("Pick a monster, object or location.", "").strip()
    log("  [look %d,%d] %s -> %s" % (x, y, desc[:90], r))
    _CLS[key] = r
    return r


def wait_turn(g: Game, st: S, log: Log = default_log) -> None:
    """Pass one turn even with a monster adjacent."""
    t = turn(g)
    cmd(g, st, "s", log)
    if turn(g) == t:
        cmd(g, st, "ms", log)


def pickup_food(g: Game, st: S, log: Log = default_log) -> bool:
    """Pick up food items on this square (',' then menu or direct)."""
    settle(g, st, log)
    g.press(",")
    got = False
    for _ in range(4):
        n = g.need
        if isinstance(n, MenuNeed):
            rows = [r for r in g.menu_rows() if r.selectable
                    and any(f in r.text for f in FOODS + ("dagger",))]
            g.select(rows)
            got = bool(rows)
        elif isinstance(n, YnNeed):
            ok = any(f in n.prompt for f in FOODS + ("dagger",))
            g.press("y" if ok else "n")
            got = got or ok
        else:
            break
    settle(g, st, log)
    return got


def overview(g: Game, st: S, log: Log = default_log) -> str:
    """Text of #overview (dungeon overview)."""
    settle(g, st, log)
    g.press("#")
    if isinstance(g.need, LineNeed):
        g.type("overview")
    out: list[str] = []
    for _ in range(4):
        n = g.need
        if isinstance(n, (AckNeed, MenuNeed)):
            out.append(g.text())
            if isinstance(n, AckNeed):
                g.ack()
            else:
                g.cancel()
        else:
            break
    out += [m.text for m in g.obs.messages]
    settle(g, st, log)
    return "\n".join(out)


def throw(g: Game, st: S, item: str, d: tuple[int, int], log: Log = default_log) -> list[str]:
    settle(g, st, log)
    g.press("t")
    if isinstance(g.need, YnNeed):
        g.press(item)
    if isinstance(g.need, KeyNeed) and g.need.kind == "direction":
        g.press(DIRS[d])
    return settle(g, st, log)


def has_item(g: Game, st: S, letter: str, log: Log = default_log) -> bool:
    settle(g, st, log)
    g.press("i")
    found = False
    if isinstance(g.need, MenuNeed):
        found = any(r.key == ord(letter) for r in g.menu_rows() if r.selectable)
        g.cancel()
    settle(g, st, log)
    return found
