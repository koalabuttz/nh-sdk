"""b4hk1 dive: explore, fight what is next to the hero, eat corpses when hungry,
pray when Weak or low, go down when the level's stairs are known.

Run: nhsdk run b4hk1 bots/b4hk1/dive.py
"""

from __future__ import annotations

import json
from collections import deque
from pathlib import Path
from typing import Any

from nhsdk import Fact, Game, YnNeed, here, look, settle, travel, travel_to

TARGET_DEPTH = 5      # stop descending once this depth is reached
MAX_ITER = 150        # loop bound for one run
SAFE_FOOD = ("newt", "jackal", "rat", "gecko", "grid bug", "lichen",
             "food ration", "tripe", "fortune cookie", "apple", "carrot")
MONSTER_CHARS = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ@&':;")  # ':' newts, ';' eels
BAD_FOOD = ("kobold", "cockatrice", "chickatrice", "green slime", "were", "human", "elf", "dog", "cat", "pony", "horse")
DIRS = {"h": (-1, 0), "l": (1, 0), "k": (0, -1), "j": (0, 1),
        "y": (-1, -1), "u": (1, -1), "b": (-1, 1), "n": (1, 1)}
STATE = Path(__file__).with_name("state.json")
KILLS: list[tuple[tuple[int, int], int]] = []   # (square, turn) of kills this run


def load_state(game: Game) -> dict[str, Any]:
    st: dict[str, Any] = {}
    if STATE.exists():
        st = json.loads(STATE.read_text())
    if st.get("character") != game.character:
        st = {"character": game.character, "last_pray": -10000, "skip_food": []}
    return st


def save_state(st: dict[str, Any]) -> None:
    STATE.write_text(json.dumps(st))


def said(game: Game) -> str:
    last = game.last
    return " | ".join(m.text for m in last.messages) if last else ""


def blocked_cells(game: Game) -> set[str]:
    return set(" -|^`0}")


def walkable(game: Game, x: int, y: int, rows: list[str]) -> bool:
    ch = rows[y][x]
    if ch in " ^`0}":
        return False
    if ch in "-|":
        # open doors are drawn as brown | or -; walls are gray
        return game.obs.cell(x, y).color == "brown"
    return True


def unlock(game: Game) -> bool:
    """Acknowledge --More-- and cancel any question. True at the command prompt."""
    for _ in range(6):
        if game.need is None:
            return False
        if game.at_command:
            return True
        settle(game)
        if game.at_command:
            return True
        if game.need is None:
            return False
        print("  question open, cancelling:", game.need)
        game.cancel()
    return game.at_command


def pray(game: Game, st: dict[str, Any]) -> None:
    m = game.mark()
    game.press("#")
    game.type("pray")
    if isinstance(game.need, YnNeed):
        game.press("y")
    settle(game)
    st["last_pray"] = game.obs.stats.time or 0
    text = " | ".join(x.text for x in game.since(m).messages)
    if "Tyr is pleased" not in text and "Tyr is well-pleased" not in text and "satisfied" not in text and "content" not in text:
        st["no_pray"] = True   # the god is not pleased: never pray again on this character
    save_state(st)
    print("  PRAY:", text)


def eat_here(game: Game, desperate: bool = False) -> bool:
    """Eat the food on the hero's square. Weak or worse: any corpse but a few bad ones.

    A corpse is eaten only when this run killed the monster on this square
    within 40 turns: old corpses are tainted (fatal food poisoning, seed 102).
    """
    text = here(game).text.lower()
    if "statue" in text or "you see no objects" in text or "nothing here" in text:
        return False
    if "corpse" in text:
        hero = game.obs.hero
        now = game.obs.stats.time or 0
        fresh = any(pos == hero and now - t <= 40 for pos, t in KILLS)
        if not fresh:
            return False
    elif not any(name in text for name in SAFE_FOOD):
        return False
    if any(name in text for name in BAD_FOOD):
        return False
    if not desperate and not any(name in text for name in SAFE_FOOD):
        return False
    game.press("e")
    if isinstance(game.need, YnNeed) and "eat it" in game.need.prompt:
        game.press("y")
    elif isinstance(game.need, YnNeed):
        game.cancel()   # "What do you want to eat?": nothing edible here, the pack has none
        return False
    unlock(game)
    print("  ATE here:", text[:60], "->", said(game)[:120])
    return True


def food_target(game: Game, st: dict[str, Any]) -> tuple[int, int] | None:
    hero = game.obs.hero
    if hero is None:
        return None
    skip = {tuple(p) for p in st.get("skip_food", [])}
    best = None
    for x, y in game.obs.find("%"):
        if (x, y) in skip:
            continue
        d = max(abs(x - hero[0]), abs(y - hero[1]))
        if d <= 12 and (best is None or d < best[0]):
            best = (d, (x, y))
    return best[1] if best else None


def fight(game: Game) -> bool:
    """Step into an adjacent hostile letter. Peacefuls are declined at the prompt."""
    hero = game.obs.hero
    if hero is None:
        return False
    pets = set(game.obs.where(Fact.PET))
    hx, hy = hero
    for key, (dx, dy) in DIRS.items():
        x, y = hx + dx, hy + dy
        if not (0 <= x < 80 and 0 <= y < 21):
            continue
        ch = game.obs.cell(x, y).char
        if ch not in MONSTER_CHARS or (x, y) in pets:
            continue
        if ch == "F" and "lichen" not in look(game, x, y).text.lower():
            continue  # molds hurt when hit; only a lichen is safe to melee
            continue
        game.press(key)
        if isinstance(game.need, YnNeed):
            print("  peaceful at", (x, y), "-", game.need.prompt, "declined")
            game.cancel()
            return False
        print("  attack", ch, "at", (x, y), "->", said(game)[:160])
        if "You kill" in said(game):   # zombies ("destroy") leave old corpses: not fresh
            KILLS.append(((x, y), game.obs.stats.time or 0))
        return True
    return False


def hostile_adjacent(game: Game) -> bool:
    hero = game.obs.hero
    if hero is None:
        return False
    pets = set(game.obs.where(Fact.PET))
    hx, hy = hero
    for dx, dy in DIRS.values():
        x, y = hx + dx, hy + dy
        if 0 <= x < 80 and 0 <= y < 21 and game.obs.cell(x, y).char in MONSTER_CHARS - {"F"} and (x, y) not in pets:
            return True
    return False


def frontier(game: Game, done: set[tuple[int, int]]) -> tuple[int, int] | None:
    """Nearest known walkable cell next to unknown ' ', preferring one 6+ steps away."""
    rows = game.obs.rows()
    hero = game.obs.hero
    if hero is None:
        return None
    dist = {hero: 0}
    pets_now = set(game.obs.where(Fact.PET))
    q: deque[tuple[int, int]] = deque([hero])
    near: tuple[int, int] | None = None
    while q:
        x, y = q.popleft()
        if (x, y) != hero and (x, y) not in done:
            if any(0 <= x + dx < 80 and 0 <= y + dy < 21 and rows[y + dy][x + dx] == " "
                   for dx, dy in DIRS.values()):
                # rock next to a corridor is blank too, so every unvisited corridor
                # square counts; each one is visited once (done) and the walk ends
                if dist[(x, y)] >= 6:
                    return (x, y)
                if near is None:
                    near = (x, y)
        for dx, dy in DIRS.values():
            nx, ny = x + dx, y + dy
            if not (0 <= nx < 80 and 0 <= ny < 21) or (nx, ny) in dist:
                continue
            if not walkable(game, nx, ny, rows) or (
                    rows[ny][nx] in MONSTER_CHARS and (nx, ny) not in pets_now):
                continue
            dist[(nx, ny)] = dist[(x, y)] + 1
            q.append((nx, ny))
    return near


def hero_xy(game: Game) -> tuple[int, int]:
    return game.obs.hero or (0, 0)


def dead_ends(game: Game) -> list[tuple[int, int]]:
    """Known corridor squares with at most one corridor neighbour."""
    rows = game.obs.rows()
    out = []
    for y in range(21):
        for x in range(80):
            if rows[y][x] != "#":
                continue
            n = sum(rows[y + dy][x + dx] == "#" for dx, dy in DIRS.values()
                    if 0 <= x + dx < 80 and 0 <= y + dy < 21)
            if n <= 1:   # one corridor neighbour: the corridor ends here (a door may be beside it)
                out.append((x, y))
    return out


def wall_spots(game: Game) -> list[tuple[int, int]]:
    """Floor squares beside a wall with unknown rock behind it: a hidden door may be there."""
    rows = game.obs.rows()
    out = []
    for y in range(1, 20):
        for x in range(2, 78):
            if rows[y][x] != ".":
                continue
            if rows[y][x - 1] in "|-" and rows[y][x - 2] == " ":
                out.append((x, y))
            elif rows[y][x + 1] in "|-" and rows[y][x + 2] == " ":
                out.append((x, y))
            elif rows[y - 1][x] in "|-" and rows[y - 2][x] == " ":
                out.append((x, y))
            elif rows[y + 1][x] in "|-" and rows[y + 2][x] == " ":
                out.append((x, y))
    return out


def open_adjacent_door(game: Game) -> bool:
    """Travel will not open a door; stepping into one does (autoopen). Kick a locked one."""
    hero = game.obs.hero
    if hero is None:
        return False
    for key in "hjkl":
        dx, dy = DIRS[key]
        x, y = hero[0] + dx, hero[1] + dy
        if 0 <= x < 80 and 0 <= y < 21 and game.obs.cell(x, y).char == "+":
            game.press(key)
            if "locked" in said(game):
                print("  locked door at", (x, y), "- kicking")
                game.press("^D")
                game.press(key)
            print("  door", (x, y), "->", said(game)[:100])
            return True
    return False


def main(game: Game) -> None:
    st = load_state(game)
    done: set[tuple[int, int]] = set()
    start_depth = game.obs.stats.depth
    fails = 0
    searched: set[tuple[int, int]] = set()
    it = 0
    for it in range(MAX_ITER):
        if not unlock(game):
            print("episode closed:", game.ending)
            break
        if game.obs.hero is not None:
            done.add(game.obs.hero)   # every square the hero stands on counts as visited
        s = game.obs.stats
        hp, hpmax = s.hp or 0, s.hp_max or 1
        turn = s.time or 0
        depth = s.depth or 1
        hostile = hostile_adjacent(game)
        last_pray = int(st.get("last_pray", -10000))
        gap = turn - last_pray
        desperate = s.hunger == "Fainting" or hp <= max(5, hpmax // 7)
        prayer_ok = gap > (700 if desperate else 1200) and turn > 100 and not st.get("no_pray")

        if (hp <= max(5, hpmax // 7) or s.hunger in ("Weak", "Fainting")) and prayer_ok:
            print("  pray: hp", hp, "/", hpmax, "hunger", s.hunger, "T", turn)
            pray(game, st)
            continue
        if fight(game):
            continue
        if hp < hpmax * 0.5 and not hostile:
            game.count("s", 20)
            continue
        if s.hunger in ("Hungry", "Weak", "Fainting"):
            if eat_here(game, desperate=s.hunger != "Hungry"):
                continue
            tgt = food_target(game, st)
            if tgt is not None:
                r = travel(game, *tgt)
                if game.obs.hero == tgt and eat_here(game) is False:
                    st.setdefault("skip_food", []).append(list(tgt))
                    save_state(st)
                if r.reason == "no_progress":
                    st.setdefault("skip_food", []).append(list(tgt))
                continue

        if game.obs.find(">"):
            if depth >= TARGET_DEPTH:
                print("  target depth reached:", depth)
                break
            if (s.xl or 1) >= depth:
                r = travel_to(game, ">")
                if r.ok:
                    game.press(">")
                    print("  descend from", depth, "xl", s.xl, "hp", hp, "/", hpmax, "T", turn)
                    done.clear()
                    continue
                print("  stairs:", r.reason, [m.text for m in r.outcome.messages][:3])

        if open_adjacent_door(game):
            continue
        target = frontier(game, done)
        if target is None:
            # the stairs can hide under an object, so ask the game where '>' is
            if depth < TARGET_DEPTH and (s.xl or 1) >= depth:
                r = travel_to(game, ">")
                print("  travel_to '>' with the map explored:", r.reason)
                if r.ok:
                    game.press(">")
                    print("  descend from", depth, "xl", s.xl, "hp", hp, "/", hpmax, "T", turn)
                    done.clear()
                    continue
            ends = [p for p in dead_ends(game) + wall_spots(game) if p not in searched]
            if not ends or len(searched) >= 12:
                print("  no frontier, no dead end left, at", game.obs.hero)
                break
            # hidden passages sit at corridor dead ends: go there and search
            spot = min(ends, key=lambda p: max(abs(p[0] - hero_xy(game)[0]), abs(p[1] - hero_xy(game)[1])))
            print("  searching dead end", spot)
            rt = travel(game, *spot)
            if rt.reason == "arrived":
                game.count("s", 15)
            searched.add(spot)
            continue
        r = travel(game, *target)
        rows_after = game.obs.rows()
        hx, hy = game.obs.hero or target
        open_sides = sum(
            walkable(game, hx + dx, hy + dy, rows_after)
            for dx, dy in DIRS.values()
            if 0 <= hx + dx < 80 and 0 <= hy + dy < 21)
        if r.reason == "arrived" and open_sides <= 1 and not hostile_adjacent(game):
            # a corridor dead end (checked after arriving): the next square may be hidden
            print("  dead end at", target, "- searching")
            game.count("s", 8)
        if game.obs.hero is not None:
            done.add(game.obs.hero)
        done.add(target)
        if r.reason == "no_progress":
            fails += 1
            if fails > 25:
                print("  too many no_progress")
                break
        else:
            fails = 0

    s = game.obs.stats
    print("SUMMARY iters", it + 1, "depth", s.depth, "start", start_depth, "xl", s.xl,
          "hp", s.hp, "/", s.hp_max, "T", s.time, "hunger", s.hunger)
