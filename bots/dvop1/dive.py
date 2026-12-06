"""dvop1 dive: explore each level until '>' is known, then go down.

One run plays until MAX_ACTIONS actions, the 5,000-turn cap, or death.
State (visited squares, prayer turn) lives in state.json per character.
"""

from __future__ import annotations

import json
import re
from collections import deque
from pathlib import Path
from typing import Any

from nhsdk import (AckNeed, Fact, Game, GameOver, KeyNeed, LineNeed, MenuNeed,
                   PositionNeed, Result, YnNeed, look, settle, travel, travel_to)

MAX_ACTIONS = 4000
TURN_CAP = 5000
STATE = Path(__file__).with_name("state.json")

DIRS: dict[tuple[int, int], str] = {
    (-1, 0): "h", (1, 0): "l", (0, -1): "k", (0, 1): "j",
    (-1, -1): "y", (1, -1): "u", (-1, 1): "b", (1, 1): "n",
}
MONSTER_CHARS = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ@&;:'~")
ITEM_CHARS = set(")[%?/=!(\"*$")
FLOOR_CHARS = set(".#<>_{") | ITEM_CHARS

state: dict[str, Any] = {}
TRAPS_NOW: dict[tuple[int, int], str] = {}
FLOOK: dict[str, str] = {}
SLEEPERS: set[tuple[int, int]] = set()
SAFE_F = ("lichen", "brown mold", "violet fungus", "shrieker", "yellow mold")


HP_NOW = [0]
HP_MAX = [1]


def f_ok(x: int, y: int) -> bool:
    k = "%d,%d" % (x, y)
    if k not in FLOOK or HP_NOW[0] >= 25:
        return True  # unknown: go next to it and farlook; strong enough for passive damage
    return any(n in FLOOK.get("%d,%d" % (x, y), "") for n in SAFE_F)
SEARCHING = [False]
BAD_TRAPS = ("web", "land mine", "fire trap", "polymorph trap", "sleeping gas",
             "spiked pit", "magic trap", "anti-magic", "rust trap", "statue trap")
BOULDER_OK = [False]
log_lines: list[str] = []


def say(s: str) -> None:
    print(s)
    log_lines.append(s)


def save_state() -> None:
    STATE.write_text(json.dumps(state))


def lvl_key(game: Game) -> str:
    st = game.obs.stats
    return str(st.depth if st.depth is not None else st.level)


def lvl(game: Game) -> dict[str, Any]:
    levels: dict[str, Any] = state.setdefault("levels", {})
    k = lvl_key(game)
    if k not in levels:
        levels[k] = {"visited": [], "bad": [], "searched": {}, "traps": {},
                     "kicks": {}}
    d: dict[str, Any] = levels[k]
    return d


def is_door(game: Game, x: int, y: int) -> bool:
    c = game.obs.cell(x, y)
    if c.char == "+" and c.color == "brown":
        return True
    if c.char in "|-" and c.color == "brown":
        return True
    if c.char in ".@" and 1 <= x < 79 and 1 <= y < 20:
        o = game.obs
        lr = o.cell(x - 1, y).char in "|-" and o.cell(x + 1, y).char in "|-"
        ud = o.cell(x, y - 1).char in "|-" and o.cell(x, y + 1).char in "|-"
        return lr or ud
    return False


def passable(game: Game, x: int, y: int, blocked: set[tuple[int, int]]) -> bool:
    if (x, y) in blocked or (x, y) in SLEEPERS:
        return False
    c = game.obs.cell(x, y)
    ch = c.char
    if ch in "`0" and BOULDER_OK[0]:
        return True
    if ch == "^":
        tt = TRAPS_NOW.get((x, y), "")
        return not any(b in tt for b in BAD_TRAPS)
    if ch in FLOOR_CHARS:
        if ch == "#" and c.color in ("green", "cyan"):
            return False  # tree, iron bars
        return True
    if is_door(game, x, y):
        return True
    f = game.obs.fact(x, y)
    if f & Fact.HERO or f & Fact.PET:
        return True
    if f & Fact.STATUE:
        return False
    if ch == "F":
        return f_ok(x, y)
    if ch in MONSTER_CHARS:
        return ch not in "e"
    return False


def neighbors(game: Game, x: int, y: int, blocked: set[tuple[int, int]],
              bad: set[tuple[int, int, int, int]]) -> list[tuple[int, int]]:
    out = []
    door_here = is_door(game, x, y)
    for (dx, dy) in DIRS:
        nx, ny = x + dx, y + dy
        if not (0 <= nx < 80 and 1 <= ny < 21):
            continue
        if not passable(game, nx, ny, blocked):
            continue
        if dx != 0 and dy != 0 and (door_here or is_door(game, nx, ny)):
            continue
        if (x, y, nx, ny) in bad:
            continue
        out.append((nx, ny))
    return out


def bfs(game: Game, start: tuple[int, int], blocked: set[tuple[int, int]],
        bad: set[tuple[int, int, int, int]]) -> dict[tuple[int, int], tuple[int, int] | None]:
    prev: dict[tuple[int, int], tuple[int, int] | None] = {start: None}
    q = deque([start])
    while q:
        cur = q.popleft()
        if cur != start and game.obs.cell(*cur).char == "+":
            continue  # do not path through closed doors; they are targets
        for n in neighbors(game, cur[0], cur[1], blocked, bad):
            if n not in prev:
                prev[n] = cur
                q.append(n)
    return prev


def first_step(prev: dict[tuple[int, int], tuple[int, int] | None],
               target: tuple[int, int]) -> tuple[int, int]:
    cur = target
    while True:
        p = prev[cur]
        if p is None:
            return cur
        if prev[p] is None:
            return cur
        cur = p


def handle_prompt(game: Game) -> None:
    """Answer whatever is open, conservatively."""
    for _ in range(20):
        need = game.need
        if need is None or game.at_command:
            return
        if isinstance(need, AckNeed):
            game.ack()
        elif isinstance(need, MenuNeed):
            if need.mode == "none":
                game.select([])
            else:
                game.cancel()
        elif isinstance(need, YnNeed):
            p = need.prompt
            say("prompt: " + p)
            if "Really attack" in p:
                game.press("n")
            elif p.startswith("Really step") or p.startswith("Really climb"):
                bad_t = any(b in p for b in BAD_TRAPS)
                if "web" in p and (SEARCHING[0] or HP_NOW[0] * 10 >= HP_MAX[0] * 6):
                    bad_t = False
                game.press("n" if bad_t else "y")
            elif "possessions identified" in p or "want to see" in p:
                game.press("n")
            elif need.choices and "n" in need.choices:
                game.press("n")
            else:
                game.cancel()
        else:
            game.cancel()


def msgs_since(game: Game, c: int) -> list[str]:
    return [m.text for m in game.log.since(c)]


def pray(game: Game) -> str:
    c = game.log.cursor
    game.press("#")
    game.type("pray")
    if isinstance(game.need, YnNeed):
        game.press("y")
    settle(game)
    handle_prompt(game)
    st = game.obs.stats
    state["last_prayer"] = st.time
    save_state()
    t = " / ".join(msgs_since(game, c))
    if "hunger" in t or "content" in t or "stomach" in t:
        state["nut"] = 900
    say("PRAYED at T%s: %s" % (st.time, t))
    return t


def can_pray(game: Game) -> bool:
    t = game.obs.stats.time or 0
    last = state.get("last_prayer")
    if last is None:
        return t > 150
    return t - int(last) > 1000


def eat(game: Game) -> bool:
    c = game.log.cursor
    game.press("e")
    need = game.need
    if isinstance(need, YnNeed) and "eat it" in need.prompt:
        game.press("n")
        need = game.need
    if isinstance(need, YnNeed) and need.letters:
        inv = state.get("food_letters", "d")
        pick = None
        for ch in need.letters:
            if ch in inv:
                pick = ch
                break
        if pick is None:
            pick = need.letters[0]
        game.select(pick)
        settle(game)
        handle_prompt(game)
        say("ATE %s: %s" % (pick, " / ".join(msgs_since(game, c))))
        state["nut"] = int(state.get("nut", 0)) + 600
        return True
    game.cancel()
    settle(game)
    say("nothing to eat: " + " / ".join(msgs_since(game, c)))
    return False


def adjacent_hostiles(game: Game, hero: tuple[int, int]) -> list[tuple[int, int]]:
    out = []
    peace: set[tuple[int, int]] = set(tuple(p) for p in state.get("peaceful_now", []))
    for (dx, dy) in DIRS:
        x, y = hero[0] + dx, hero[1] + dy
        if not (0 <= x < 80 and 0 <= y < 21):
            continue
        ch = game.obs.cell(x, y).char
        f = game.obs.fact(x, y)
        if ch in MONSTER_CHARS and not (f & (Fact.PET | Fact.STATUE | Fact.HERO)):
            if ch == "e":
                continue
            if ch == "F":
                k = "%d,%d" % (x, y)
                if k not in FLOOK:
                    FLOOK[k] = look(game, x, y).text
                if not f_ok(x, y):
                    continue
            if (x, y) in peace or (x, y) in SLEEPERS:
                continue
            if ch == "I" and not state.get("hurt_now"):
                continue
            out.append((x, y))
    return out


def adjacent_awake(game: Game, hero: tuple[int, int]) -> list[tuple[int, int]]:
    return [p for p in adjacent_hostiles(game, hero) if p not in SLEEPERS]


def attack(game: Game, hero: tuple[int, int], tgt: tuple[int, int]) -> None:
    r = look(game, *tgt)
    txt = r.text
    if "asleep" in txt and not [q for q in adjacent_awake(game, hero) if q != tgt]:
        SLEEPERS.add(tgt)
        state.setdefault("peaceful_now", []).append(list(tgt))
        say("leaving sleeper at %s: %s" % (tgt, txt.splitlines()[0] if txt else ""))
        return
    if "peaceful" in txt or "tame" in txt:
        peace = state.setdefault("peaceful_now", [])
        peace.append(list(tgt))
        say("peaceful at %s: %s" % (tgt, txt.splitlines()[0] if txt else ""))
        return
    d = DIRS[(tgt[0] - hero[0], tgt[1] - hero[1])]
    c = game.log.cursor
    mk = game.mark()
    game.keys("F" + d)
    settle(game)
    handle_prompt(game)
    if not game.since(mk).took_time:
        state.setdefault("peaceful_now", []).append(list(tgt))
    m = msgs_since(game, c)
    for line in m:
        mm = re.search(r"You kill the (.+?)!", line)
        if mm:
            kills = state.setdefault("kills", [])
            kills.append([tgt[0], tgt[1], mm.group(1), game.obs.stats.time or 0,
                          lvl_key(game)])
            state["kills"] = kills[-10:]
    if m:
        say("fight %s: %s" % (txt.splitlines()[0] if txt else "?", " / ".join(m)))


SAFE_CORPSES = {
    "gnome", "gnome lord", "gnome king", "dwarf", "hobbit", "jackal", "newt",
    "sewer rat", "giant rat", "coyote", "fox", "goblin", "hill orc",
    "Mordor orc", "Uruk-hai", "rothe", "gecko", "lichen", "hobgoblin",
    "dwarf lord", "gnome mummy", "werejackal", "jackalwere", "acid blob",
    "giant bat", "bat", "iguana", "lizard", "gray unicorn", "pony",
    "giant beetle", "killer bee", "soldier ant", "fire ant", "orc",
    "hill giant", "wolf", "jaguar", "lynx", "panther", "imp", "manes",
    "homunculus", "water moccasin", "snake", "cave spider", "centipede",
    "dingo", "large dog", "woodchuck", "mountain nymph", "water nymph",
    "wood nymph", "giant ant", "dwarf zombie",
}
BAD_CORPSES = {"dwarf zombie", "gnome mummy", "kobold", "large kobold",
               "kobold lord", "werejackal", "acid blob", "killer bee",
               "soldier ant", "water moccasin", "snake", "centipede",
               "cave spider", "homunculus", "mountain nymph", "water nymph",
               "wood nymph", "manes", "imp", "giant bat", "bat"}


CORPSE_NUT = {"dwarf": 300, "hobbit": 200, "jackal": 250, "gnome lord": 120,
              "gnome": 100, "gnome king": 150, "dwarf lord": 300, "coyote": 250,
              "fox": 250, "hill orc": 200, "Mordor orc": 200, "Uruk-hai": 300,
              "rothe": 100, "newt": 20, "lichen": 200, "goblin": 50,
              "hobgoblin": 200, "giant rat": 30, "sewer rat": 12, "wolf": 250,
              "pony": 250, "dingo": 200, "jaguar": 600, "gecko": 20}


def try_corpse(game: Game, hero: tuple[int, int], t: int, desperate: bool = False) -> bool:
    kills = state.get("kills", [])
    for k in reversed(kills):
        x, y, name, kt, lk = k
        if lk != lvl_key(game) or t - kt > (45 if desperate else 30) or \
                (CORPSE_NUT.get(name, 100) < 50 and not desperate):
            continue
        if name not in SAFE_CORPSES or name in BAD_CORPSES:
            continue
        if game.obs.cell(x, y).char != "%" and (x, y) != hero:
            continue
        if (x, y) != hero:
            r = travel(game, x, y)
            settle(game)
            handle_prompt(game)
            if game.obs.hero != (x, y):
                say("corpse travel failed: %s" % r.reason)
                kills.remove(k)
                return True
        c = game.log.cursor
        game.press("e")
        need = game.need
        ate = False
        while isinstance(need, YnNeed) and "eat it?" in need.prompt:
            if name in need.prompt and "corpse" in need.prompt:
                game.press("y")
                ate = True
                break
            game.press("n")
            need = game.need
        if not ate and not game.at_command:
            game.cancel()
        settle(game)
        handle_prompt(game)
        kills.remove(k)
        said = " / ".join(msgs_since(game, c))
        if ate and "finish eating" in said:
            state["nut"] = int(state.get("nut", 0)) + CORPSE_NUT.get(name, 100)
        say("corpse %s: %s" % (name, said))
        return True
    return False


def nearby_hostile(game: Game, hero: tuple[int, int], t: int) -> tuple[int, int] | None:
    cache: dict[str, str] = state.setdefault("look_cache", {})
    if state.get("look_cache_t") != t:
        cache.clear()
        state["look_cache_t"] = t
    best = None
    bd = 99
    for y in range(max(1, hero[1] - 4), min(21, hero[1] + 5)):
        for x in range(max(0, hero[0] - 4), min(80, hero[0] + 5)):
            if (x, y) == hero:
                continue
            ch = game.obs.cell(x, y).char
            f = game.obs.fact(x, y)
            if ch not in MONSTER_CHARS or f & (Fact.PET | Fact.STATUE | Fact.HERO):
                continue
            if ch in "eF~I":
                continue
            d = max(abs(x - hero[0]), abs(y - hero[1]))
            if d <= 1 or d >= bd:
                continue
            k = "%d,%d" % (x, y)
            if k not in cache:
                cache[k] = look(game, x, y).text
            txt = cache[k]
            if "peaceful" in txt or "tame" in txt or "statue" in txt:
                continue
            best, bd = (x, y), d
    return best


def check_traps(game: Game) -> list[tuple[int, int]]:
    """Look at newly seen traps once; return trap doors / holes / level teleporters."""
    L = lvl(game)
    traps: dict[str, str] = L["traps"]
    good = []
    TRAPS_NOW.clear()
    for (x, y) in game.obs.find("^"):
        k = "%d,%d" % (x, y)
        if k not in traps:
            r = look(game, x, y)
            traps[k] = r.text
            say("trap at %s: %s" % (k, r.text.replace("\n", " ")))
        t = traps[k]
        TRAPS_NOW[(x, y)] = t
        if "trap door" in t or "hole" in t or "level teleporter" in t:
            good.append((x, y))
    return good


def search_target(game: Game, prev: dict[tuple[int, int], tuple[int, int] | None]) -> tuple[int, int] | None:
    """Pick a square to search from: next to rock/wall, facing big unknown areas."""
    L = lvl(game)
    searched: dict[str, int] = L["searched"]
    rows = game.obs.rows()
    hero = game.obs.hero
    assert hero is not None
    best = None
    best_score = -1e9
    for (x, y) in prev:
        ch = rows[y][x]
        if ch not in ".#" and (x, y) != hero:
            continue
        # must touch something searchable (rock or wall)
        walls = 0
        pas = 0
        for (dx, dy) in DIRS:
            nx, ny = x + dx, y + dy
            if not (0 <= nx < 80 and 1 <= ny < 21):
                continue
            c = rows[ny][nx]
            if c in " |-":
                walls += 1
            elif c in ".#+<>{_@" or c in ITEM_CHARS or c in MONSTER_CHARS:
                pas += 1
        if walls == 0:
            continue
        unk = 0
        for yy in range(max(1, y - 7), min(21, y + 8)):
            for xx in range(max(0, x - 9), min(80, x + 10)):
                if rows[yy][xx] == " ":
                    unk += 1
        n = searched.get("%d,%d" % (x, y), 0)
        dist = abs(x - hero[0]) + abs(y - hero[1])
        score = unk / 4.0 - 30 * n - 0.4 * dist
        if ch == "#" and pas <= 1:
            score += 25  # dead-end corridor
        if score > best_score:
            best_score = score
            best = (x, y)
    return best

def main(game: Game) -> None:
    global state
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    if state.get("character") != game.character:
        state = {"character": game.character, "max_depth": 0, "nut": 900,
                 "nut_t": 1}
    start_actions = 0
    try:
        run(game)
    except GameOver:
        say("GAME OVER")
    finally:
        save_state()
        st = game.obs.stats
        print("END: T=%s Dlvl=%s HP=%s/%s XL=%s hunger=%s max_depth=%s" % (
            st.time, st.depth, st.hp, st.hp_max, st.xl, st.hunger, state.get("max_depth")))
        if game.ending:
            print("ENDING:", game.ending)
        _ = start_actions


FOOD_WORDS = ("food ration", "lembas", "cram ration", "K-ration", "C-ration",
              "fortune cookie", "apple", "orange", "banana", "carrot", "melon",
              "pear", "cream pie", "candy bar", "pancake", "tortilla",
              "slime mold", "kelp frond", "eucalyptus leaf", "meatball",
              "meat stick", "huge chunk of meat", "egg", "tin")


def is_food(text: str) -> bool:
    if "corpse" in text:
        return False
    return any(w in text for w in FOOD_WORDS)


def pick_food(game: Game, said: list[str]) -> None:
    if not any(("You see here" in m and is_food(m)) or "Things that are here" in m
               for m in said):
        return
    if any("zorkmid" in m or "for sale" in m or "unpaid" in m for m in said):
        return
    c = game.log.cursor
    game.press(",")
    need = game.need
    if isinstance(need, MenuNeed):
        rows = [r for r in game.menu_rows() if r.selectable and is_food(r.text)
                and "zorkmid" not in r.text and "for sale" not in r.text]
        game.select(rows)
    elif isinstance(need, YnNeed):
        game.cancel()
    settle(game)
    handle_prompt(game)
    got = " / ".join(msgs_since(game, c))
    if " - " in got:
        state["no_food"] = False
    say("pickup: " + got)


def in_mines(game: Game) -> bool:
    game.press("^O")
    text = ""
    for _ in range(5):
        need = game.need
        if isinstance(need, AckNeed):
            text += game.text() + "\n"
            game.ack()
        elif isinstance(need, MenuNeed):
            text += game.text() + "\n"
            game.cancel()
        else:
            break
    settle(game)
    handle_prompt(game)
    heading = ""
    for line in text.splitlines():
        st = line.strip()
        if not st:
            continue
        if not line.startswith((" ", "\t")) and not st.startswith("Level"):
            heading = st
        if "You are here" in line:
            say("overview: %s | %s" % (heading, st))
            return "Mines" in heading
    say("overview unparsed: " + text.replace("\n", " | ")[:300])
    return False


def engrave_elbereth(game: Game) -> str:
    c = game.log.cursor
    game.press("E")
    for _ in range(8):
        need = game.need
        if isinstance(need, YnNeed) and need.letters is not None:
            game.select("-") if "-" in need.letters else game.press("-")
        elif isinstance(need, YnNeed):
            if "add to" in need.prompt:
                game.press("n")
            elif "Do you want to" in need.prompt:
                game.press("y")
            else:
                game.press("n")
        elif isinstance(need, LineNeed):
            game.type("Elbereth")
        elif isinstance(need, AckNeed):
            game.ack()
        elif game.at_command or need is None:
            break
        else:
            game.cancel()
    settle(game)
    handle_prompt(game)
    t = " / ".join(msgs_since(game, c))
    say("ENGRAVE: " + t)
    return t


def run(game: Game) -> None:
    settle(game)
    handle_prompt(game)
    actions = 0
    stuck = 0
    last_pos: tuple[int, int] | None = None
    last_turn = -1
    idle = 0
    idle_t = -1
    while actions < MAX_ACTIONS:
        actions += 1
        if game.closed:
            return
        tnow = game.obs.stats.time or 0
        SEARCHING[0] = False
        if tnow == idle_t:
            idle += 1
        else:
            idle, idle_t = 0, tnow
        if idle == 40 and game.at_command:
            say("IDLE LOOP at T%d hero %s; last msgs: %s" % (tnow, game.obs.hero,
                [m.text for m in game.log.last(6)]))
            game.keys("ms")
            settle(game)
            handle_prompt(game)
            continue
        if not game.at_command:
            settle(game)
            handle_prompt(game)
            if not game.at_command:
                say("cannot reach command prompt: %s" % game.need)
                return
        st = game.obs.stats
        t = st.time or 0
        if t >= TURN_CAP:
            say("TURN CAP reached")
            return
        if st.depth is not None and st.depth > int(state.get("max_depth", 0)):
            state["max_depth"] = st.depth
            say("NEW DEPTH %d at T%d (HP %s/%s XL %s)" % (st.depth, t, st.hp, st.hp_max, st.xl))
            save_state()
        if t != last_turn:
            state["peaceful_now"] = []
            if t % 20 == 0:
                BOULDER_OK[0] = False
            last_turn = t
        hero = game.obs.hero
        if hero is None:
            say("no hero position")
            game.press("s")
            continue
        L = lvl(game)
        if state.get("sleep_lvl") != lvl_key(game) or t % 50 == 0:
            SLEEPERS.clear()
            state["sleep_lvl"] = lvl_key(game)
        fl = L.setdefault("flook", {})
        if FLOOK is not fl:
            FLOOK.clear()
            FLOOK.update(fl)
            L["flook"] = FLOOK
        visited = set(tuple(v) for v in L["visited"])
        if hero not in visited:
            L["visited"].append(list(hero))
            visited.add(hero)
        hp, hpmax = st.hp or 0, st.hp_max or 1
        HP_NOW[0] = hp
        HP_MAX[0] = hpmax
        state["hurt_now"] = hp < int(state.get("last_hp", hp))
        state["last_hp"] = hp
        nut = int(state.get("nut", 900)) - (t - int(state.get("nut_t", t)))
        state["nut_t"] = t
        if st.hunger == "Hungry":
            nut = min(nut, 149)
        elif st.hunger in ("Weak", "Fainting", "Fainted"):
            nut = min(nut, 49)
        elif st.hunger is None:
            nut = max(nut, 150)
        state["nut"] = nut

        # emergencies
        last_p = state.get("last_prayer")
        lowhp_pray_ok = (t > 150) if last_p is None else (t - int(last_p) > 300)
        if (hp < 6 or hp * 7 < hpmax) and lowhp_pray_ok:
            pray(game)
            continue
        if st.hunger in ("Weak", "Fainting", "Fainted"):
            if can_pray(game):
                pray(game)
                continue
            if not state.get("no_food") and eat(game):
                continue
            state["no_food"] = True
            if try_corpse(game, hero, t, desperate=True):
                continue
            if st.hunger != "Weak" and lowhp_pray_ok:
                pray(game)
                continue
        if nut < 200 and st.hunger != "Satiated" and not adjacent_hostiles(game, hero):
            if try_corpse(game, hero, t):
                continue
        if st.hunger == "Hungry":
            if not state.get("no_food"):
                if not eat(game):
                    state["no_food"] = True
                continue

        hos = adjacent_hostiles(game, hero)
        if hp * 2 < hpmax:
            state["healing"] = True
        elif hp * 20 >= hpmax * 17:
            state["healing"] = False
        low = bool(state.get("healing"))
        # resting upstairs after a retreat
        if state.get("rest_mode"):
            if hos and not low:
                attack(game, hero, hos[0])
                continue
            if hp * 5 >= hpmax * 4 or t - int(state.get("rest_t", t)) > 400:
                state["rest_mode"] = False
                c = game.log.cursor
                game.press(">")
                settle(game)
                handle_prompt(game)
                say("REST DONE, back down: " + " / ".join(msgs_since(game, c)))
                continue
            if not hos:
                mk = game.mark()
                game.count("s", 20)
                settle(game)
                handle_prompt(game)
                if not game.since(mk).took_time:
                    game.keys("ms")
                    settle(game)
                continue
        ek = "%d,%d,%s" % (hero[0], hero[1], lvl_key(game))
        on_elb = state.get("elbereth_at") == ek
        if low and not hos and on_elb:
            mk = game.mark()
            game.count("s", 10)
            settle(game)
            handle_prompt(game)
            if not game.since(mk).took_time:
                game.keys("ms")
            continue
        if False and low and not hos and (st.depth or 1) > 1 and not state.get("no_up_" + lvl_key(game)) \
                and t >= int(state.get("no_up_until", 0)):
            ru = travel_to(game, "<")
            if ru.reason == "arrived":
                c = game.log.cursor
                d0 = st.depth
                game.press("<")
                settle(game)
                handle_prompt(game)
                if game.obs.stats.depth != d0:
                    state["rest_mode"] = True
                    state["rest_t"] = t
                    say("RETREAT UP at HP %d/%d: %s" % (hp, hpmax, " / ".join(msgs_since(game, c))))
                else:
                    state["no_up_" + lvl_key(game)] = True
                continue
            if ru.reason in ("stopped", "prompt"):
                settle(game)
                handle_prompt(game)
                continue
            state["no_up_until"] = t + 30
            # cannot get to '<': fall back to Elbereth / fighting
        openn = sum(1 for (dx, dy) in DIRS
                    if 0 <= hero[0] + dx < 80 and 0 <= hero[1] + dy < 21
                    and game.obs.cell(hero[0] + dx, hero[1] + dy).char not in " |-#+")
        if hos and hp * 5 < hpmax * 2 and openn >= 6 and not lowhp_pray_ok \
                and not all(game.obs.cell(*h).char in "@H&" for h in hos):
            if state.get("elbereth_at") != ek or t - int(state.get("elbereth_t", 0)) > 15:
                engrave_elbereth(game)
                state["elbereth_at"] = ek
                state["elbereth_t"] = t
                state["elb_hp"] = hp
                continue
            ignorers = [h for h in hos if game.obs.cell(*h).char in "@H&"]
            if ignorers:
                attack(game, hero, ignorers[0])
                continue
            if state.get("hurt_now"):
                attack(game, hero, hos[0])
                continue
            game.keys("ms")
            settle(game)
            handle_prompt(game)
            continue
        if hos:
            attack(game, hero, hos[0])
            continue

        # rest if hurt and nothing around: on Elbereth
        if low:
            if not on_elb:
                engrave_elbereth(game)
                state["elbereth_at"] = ek
                state["elbereth_t"] = t
                continue
            mk = game.mark()
            game.count("s", 20)
            settle(game)
            handle_prompt(game)
            if not game.since(mk).took_time:
                game.keys("ms")
            continue

        # chase a nearby hostile (archers, wands) when healthy
        near = nearby_hostile(game, hero, t)
        if near is not None:
            bad1 = set((b[0], b[1], b[2], b[3]) for b in L["bad"] if len(b) == 5)
            prev1 = bfs(game, hero, set(), bad1)
            if near in prev1:
                step = first_step(prev1, near)
                if step != near:
                    game.press(DIRS[(step[0] - hero[0], step[1] - hero[1])])
                    settle(game)
                    handle_prompt(game)
                    continue

        # stairs down?
        excl = [tuple(e) for e in L.get("mines_down", [])]
        downs = [d for d in game.obs.find(">") if d not in excl]
        da = L.get("down_at")
        if da is not None and tuple(da) not in excl and tuple(da) != hero \
                and tuple(da) not in downs:
            downs.append((da[0], da[1]))
        good_traps = check_traps(game)
        if not game.at_command:
            continue
        on_down = (L.get("down_at") is not None and tuple(L["down_at"]) == hero
                   and tuple(hero) not in excl)
        allowed = (st.xl or 1) + 2 + max(0, (t - 2500) // 300)
        gated = (st.depth or 0) + 1 > allowed
        if gated and not L.get("no_frontier"):
            downs, on_down = [], False
        if downs or on_down:
            r: Result | None = None
            if on_down:
                arrived = True
            else:
                fails = L.setdefault("down_fail", {})
                bad9 = set((b[0], b[1], b[2], b[3]) for b in L["bad"] if len(b) == 5)
                prev9 = bfs(game, hero, set(), bad9)
                def dkey(d: tuple[int, int]) -> tuple[int, int, int]:
                    f = 1 if t - int(fails.get("%d,%d" % d, -999)) < 100 else 0
                    return (f, 0 if d in prev9 else 1, abs(d[0] - hero[0]) + abs(d[1] - hero[1]))
                downs.sort(key=dkey)
                tgt = downs[0]
                L["down_at"] = list(tgt)
                rr = travel(game, *tgt)
                if rr.reason == "no_progress" and tgt not in prev9:
                    fails["%d,%d" % tgt] = t
                arrived = rr.reason == "arrived"
                r = rr
            if arrived and hp * 10 < hpmax * 8 and t < 4200 and not hos:
                mk = game.mark()
                game.count("s", 20)
                settle(game)
                handle_prompt(game)
                if not game.since(mk).took_time:
                    game.keys("ms")
                continue
            if arrived and gated and False:
                if not L.get("camp_said"):
                    L["camp_said"] = True
                    say("CAMPING on > at Dlvl %s T%d XL%s (allowed depth %d)" % (
                        st.depth, t, st.xl, allowed))
                mk = game.mark()
                game.count("s", 20)
                settle(game)
                handle_prompt(game)
                if not game.since(mk).took_time:
                    game.keys("ms")
                continue
            if arrived:
                c = game.log.cursor
                d0 = st.depth or 0
                game.press(">")
                settle(game)
                handle_prompt(game)
                say("DOWN: " + " / ".join(msgs_since(game, c)))
                d1 = game.obs.stats.depth or 0
                if d1 > d0 and 3 <= d1 <= 5 and not state.get("avoid_mines_done") \
                        and state.get("avoid_mines", False):
                    if in_mines(game):
                        say("in the Mines: going back up")
                        game.press("<")
                        settle(game)
                        handle_prompt(game)
                        L2 = lvl(game)
                        h2 = game.obs.hero
                        if h2 is not None:
                            L2.setdefault("mines_down", []).append(list(h2))
                        L2["down_at"] = None
                    else:
                        state["avoid_mines_done"] = d1 >= 5
                continue
            assert r is not None
            if r.reason in ("stopped", "prompt"):
                settle(game)
                handle_prompt(game)
                continue
            if r.reason == "no_progress":
                tgt = downs[0]
                bad0 = set((b[0], b[1], b[2], b[3]) for b in L["bad"] if len(b) == 5)
                prev0 = bfs(game, hero, set(), bad0)
                if tgt in prev0:
                    step = first_step(prev0, tgt)
                    game.press(DIRS[(step[0] - hero[0], step[1] - hero[1])])
                    settle(game)
                    handle_prompt(game)
                    continue
                say("no path to > at %s; exploring" % (tgt,))
                if t - int(L.get("eye_wait", 0)) > 30 and any(
                        game.obs.cell(x, y).char == "e" for (x, y) in
                        [(hero[0] + dx, hero[1] + dy) for (dx, dy) in DIRS]
                        if 0 <= x < 80 and 0 <= y < 21):
                    L["eye_wait"] = t
                    game.keys("ms")
                    settle(game)
                    continue
            elif r.reason == "not_found":
                pass
            else:
                continue
        if good_traps:
            tgt = good_traps[0]
            if hero == tgt:
                game.press(">")
                settle(game)
                handle_prompt(game)
                continue
            r = travel(game, *tgt)
            say("to trap %s: %s" % (tgt, r.reason))
            settle(game)
            handle_prompt(game)
            continue

        # explore
        L["bad"] = [b for b in L["bad"] if len(b) == 5 and t - b[4] < 40]
        bad = set((b[0], b[1], b[2], b[3]) for b in L["bad"])
        prev = bfs(game, hero, set(), bad)
        rows = game.obs.rows()
        target = None
        bestd = 10**9
        dist: dict[tuple[int, int], int] = {}
        for p in prev:
            # distance by walking prev chain
            d = 0
            q: tuple[int, int] | None = prev[p]
            while q is not None:
                d += 1
                q = prev[q]
                if d > 300:
                    break
            dist[p] = d
        for p, d in dist.items():
            if p == hero or p in visited:
                if not (rows[p[1]][p[0]] == "+" and p != hero):
                    continue
            x, y = p
            ch = rows[y][x]
            frontier = ch == "+"
            if not frontier:
                for (dx, dy) in DIRS:
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < 80 and 1 <= ny < 21 and rows[ny][nx] == " ":
                        frontier = True
                        break
            if frontier and d < bestd:
                bestd = d
                target = p
        mode = "explore"
        fc = L.setdefault("food_checked", [])
        if list(hero) not in fc and rows[hero[1]][hero[0]] == "@":
            pass
        if nut < 800:
            best_f = None
            for p, d in dist.items():
                if d <= 12 and rows[p[1]][p[0]] == "%" and list(p) not in fc:
                    if best_f is None or d < dist[best_f]:
                        best_f = p
            if best_f is not None:
                target = best_f
                mode = "food"
                if max(abs(best_f[0] - hero[0]), abs(best_f[1] - hero[1])) <= 1:
                    fc.append(list(best_f))
        if target is None and gated and (game.obs.find(">") or L.get("down_at")):
            if not L.get("no_frontier"):
                L["no_frontier"] = True
                continue
        if target is None and not BOULDER_OK[0]:
            BOULDER_OK[0] = True
            say("no frontier; allowing boulders")
            continue
        if target is None:
            mode = "search"
            SEARCHING[0] = True
            eyes = [(hero[0] + dx, hero[1] + dy) for (dx, dy) in DIRS
                    if 0 <= hero[0] + dx < 80 and 0 <= hero[1] + dy < 21
                    and game.obs.cell(hero[0] + dx, hero[1] + dy).char == "e"]
            if eyes and int(L.get("eye_throws", 0)) < 6:
                L["eye_throws"] = int(L.get("eye_throws", 0)) + 1
                e0 = eyes[0]
                c = game.log.cursor
                game.press("t")
                nd = game.need
                if isinstance(nd, YnNeed) and nd.letters and "b" in nd.letters:
                    game.select("b")
                    if isinstance(game.need, KeyNeed) and game.need.kind == "direction":
                        game.press(DIRS[(e0[0] - hero[0], e0[1] - hero[1])])
                if not game.at_command:
                    settle(game)
                    handle_prompt(game)
                say("THROW at floating eye: " + " / ".join(msgs_since(game, c)))
                continue
            if not L.get("snap"):
                L["snap"] = True
                say("SEARCH MODE on Dlvl %s at T%d. Map:\n%s" % (lvl_key(game), t,
                    "\n".join(game.obs.rows())))
            if not L.get("asked_down") or t - int(L.get("asked_down", 0)) > 200:
                if L.get("asked_down"):
                    say("SEARCH MAP Dlvl %s T%d:\n%s" % (lvl_key(game), t, "\n".join(
                        r.rstrip() for r in game.obs.rows() if r.strip())))
                L["asked_down"] = t
                r2 = travel_to(game, ">")
                say("asked game for '>': %s %s" % (r2.reason, r2.target))
                if r2.target is not None and list(r2.target) not in L.get("mines_down", []):
                    L["down_at"] = list(r2.target)
                settle(game)
                handle_prompt(game)
                continue
            teles = [p2 for p2, tt in TRAPS_NOW.items() if "teleportation trap" in tt
                     and p2 in prev]
            st_t = L.get("search_tgt")
            if teles and int(L.get("tele_uses", 0)) < 8:
                target = teles[0]
                if max(abs(target[0] - hero[0]), abs(target[1] - hero[1])) <= 1:
                    L["tele_uses"] = int(L.get("tele_uses", 0)) + 1
                    say("stepping on teleport trap at %s" % (target,))
            elif st_t is not None and tuple(st_t) in prev:
                target = (st_t[0], st_t[1])
            else:
                target = search_target(game, prev)
                L["search_tgt"] = list(target) if target is not None else None
            if target is None:
                game.count("s", 10)
                continue
            if target == hero:
                k = "%d,%d" % hero
                L["searched"][k] = L["searched"].get(k, 0) + 1
                L["search_tgt"] = None
                c = game.log.cursor
                mk = game.mark()
                game.count("s", 12)
                settle(game)
                handle_prompt(game)
                if not game.since(mk).took_time:
                    game.keys("ms")
                continue
        state["dbg"] = "%s tgt=%s hero=%s" % (mode, target, hero)
        step = first_step(prev, target)
        dxy = (step[0] - hero[0], step[1] - hero[1])
        key = DIRS[dxy]
        c = game.log.cursor
        before = hero
        mk = game.mark()
        game.press(key)
        if not game.at_command:
            settle(game)
            handle_prompt(game)
        m = msgs_since(game, c)
        after = game.obs.hero
        txt = " / ".join(m)
        if game.at_command:
            pick_food(game, m)
        if after == before and not game.since(mk).took_time:
            if "locked" in txt:
                kk = "%d,%d" % step
                n = L["kicks"].get(kk, 0)
                if n > 12:
                    L["bad"].append([before[0], before[1], step[0], step[1], t])
                else:
                    L["kicks"][kk] = n + 1
                    game.press("^D")
                    if isinstance(game.need, KeyNeed) and game.need.kind == "direction":
                        game.press(key)
                    settle(game)
                    handle_prompt(game)
                    say("kick: " + " / ".join(msgs_since(game, c)))
            elif "door opens" in txt or "door resists" in txt or "stuck" in txt:
                pass
            else:
                say("blocked move %s->%s (%s): %s" % (before, step, mode, txt))
                diag = step[0] != before[0] and step[1] != before[1]
                L["bad"].append([before[0], before[1], step[0], step[1],
                                 t + (2000 if diag and not txt else 0)])
        elif "locked" in txt:
            kk = "%d,%d" % step
            n = L["kicks"].get(kk, 0)
            if n > 12:
                L["bad"].append([before[0], before[1], step[0], step[1], t])
            else:
                L["kicks"][kk] = n + 1
                game.press("^D")
                if isinstance(game.need, KeyNeed) and game.need.kind == "direction":
                    game.press(key)
                settle(game)
                handle_prompt(game)
                say("kick: " + " / ".join(msgs_since(game, c)))
        if after == last_pos:
            stuck += 1
        last_pos = after
        if actions % 100 == 0:
            save_state()
            say("... %s" % state.get("dbg"))
            say("... A%d T%s Dlvl%s HP%s/%s" % (actions, game.obs.stats.time, game.obs.stats.depth,
                                              game.obs.stats.hp, game.obs.stats.hp_max))
