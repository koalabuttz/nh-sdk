"""Shared helpers for b4hk2 scripts: explore, fight, eat, pray, descend.

Each function makes a few raw calls and stops when the game asks for something
it does not answer. Nothing here runs by itself.
"""

from __future__ import annotations

import json
from pathlib import Path

from nhsdk import (
    AckNeed, Fact, Game, KeyNeed, LineNeed, MenuNeed, Result, YnNeed, look,
    settle, travel, travel_to,
)

STATE_FILE = Path(__file__).resolve().parent / "state.json"

DIRS: dict[tuple[int, int], str] = {
    (-1, 0): "h", (0, 1): "j", (0, -1): "k", (1, 0): "l",
    (-1, -1): "y", (1, -1): "u", (-1, 1): "b", (1, 1): "n",
}
WALLS = set("-|")
MONSTER_CHARS = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ@&';:")


def load_state(game: Game) -> dict[str, object]:
    """State kept across runs; reset when the character changes."""
    state: dict[str, object] = {}
    if STATE_FILE.exists():
        loaded = json.loads(STATE_FILE.read_text())
        if isinstance(loaded, dict):
            state = {str(k): v for k, v in loaded.items()}
    if state.get("character") != game.character:
        state = {"character": game.character}
    return state


def save_state(state: dict[str, object]) -> None:
    STATE_FILE.write_text(json.dumps(state))


def hero_xy(game: Game) -> tuple[int, int]:
    hero = game.obs.hero
    if hero is None:
        raise RuntimeError("hero not on screen")
    return hero


def frontier_dist(game: Game) -> dict[tuple[int, int], int]:
    """Walking distance from the hero to every reachable known square."""
    rows = game.obs.rows()
    hx, hy = hero_xy(game)

    def passable(x: int, y: int) -> bool:
        c = rows[y][x]
        if c == " ":
            return False
        if c in WALLS:
            return str(game.obs.cell(x, y).color) == "brown"
        return True

    dist: dict[tuple[int, int], int] = {(hx, hy): 0}
    queue: list[tuple[int, int]] = [(hx, hy)]
    head = 0
    while head < len(queue):
        x, y = queue[head]
        head += 1
        for dx, dy in DIRS:
            nx, ny = x + dx, y + dy
            if 0 <= nx < 80 and 0 <= ny < 21 and (nx, ny) not in dist and passable(nx, ny):
                dist[(nx, ny)] = dist[(x, y)] + 1
                queue.append((nx, ny))
    return dist


def frontier(game: Game, skip: set[tuple[int, int]]) -> list[tuple[int, int]]:
    """Known squares reachable from the hero (walking over known floor, corridors,
    doors) that border unexplored space, nearest by walking distance first."""
    rows = game.obs.rows()
    hx, hy = hero_xy(game)

    def passable(x: int, y: int) -> bool:
        c = rows[y][x]
        if c == " ":
            return False
        if c in WALLS:
            return str(game.obs.cell(x, y).color) == "brown"
        return True

    dist: dict[tuple[int, int], int] = {(hx, hy): 0}
    queue: list[tuple[int, int]] = [(hx, hy)]
    head = 0
    while head < len(queue):
        x, y = queue[head]
        head += 1
        for dx, dy in DIRS:
            nx, ny = x + dx, y + dy
            if 0 <= nx < 80 and 0 <= ny < 21 and (nx, ny) not in dist and passable(nx, ny):
                dist[(nx, ny)] = dist[(x, y)] + 1
                queue.append((nx, ny))
    out: list[tuple[int, int]] = []
    for (x, y), _d in sorted(dist.items(), key=lambda kv: kv[1]):
        if (x, y) in skip or rows[y][x] in WALLS:
            continue
        for dx, dy in DIRS:
            nx, ny = x + dx, y + dy
            if 0 <= nx < 80 and 0 <= ny < 21 and rows[ny][nx] == " ":
                out.append((x, y))
                break
    return out


DOOR_TRIES: dict[tuple[int, int], int] = {}
WAITS: dict[tuple[int, int], int] = {}
KILLS: dict[tuple[int, int], tuple[int, str]] = {}  # square -> (turn, monster letter)
DIRS_REV: dict[str, tuple[int, int]] = {v: k for k, v in DIRS.items()}


def open_adjacent_door(game: Game) -> bool:
    """Try 'o' toward each adjacent door-like square; kick a locked one.

    Closed doors may show as '+' or as a wall character; 'o' toward a square
    with no door costs no time ("You see no door there."), so try them all.
    Returns True if something was tried that may have changed the door.
    """
    hx, hy = hero_xy(game)
    rows = game.obs.rows()
    for (dx, dy), key in DIRS.items():
        x, y = hx + dx, hy + dy
        if not (0 <= x < 80 and 0 <= y < 21) or rows[y][x] not in "+|-":
            continue
        m = game.mark()
        game.keys("o" + key)
        settle(game)
        said = game.since(m).text.lower()
        if "door opens" in said or "door is now open" in said:
            return True
        if "locked" in said:
            m = game.mark()
            game.press("^D")
            game.press(key)
            settle(game)
            return True
    return False


def explore_step(game: Game, skip: set[tuple[int, int]],
                 failed: set[tuple[int, int]]) -> Result | None:
    """One travel toward the nearest frontier square. None when nothing is left.

    ``skip`` holds squares already stood on; ``failed`` holds squares the game
    would not route to. ``failed`` is forgotten by the caller on a retry.
    """
    skip.add(hero_xy(game))
    targets = frontier(game, skip | failed)
    if not targets:
        return None
    tx, ty = targets[0]
    hx, hy = hero_xy(game)
    if game.obs.rows()[ty][tx] == "`" and max(abs(tx - hx), abs(ty - hy)) == 1:
        # A boulder is the way on: push it by walking into it.
        game.press(DIRS[(tx - hx, ty - hy)])
        settle(game)
        return travel(game, tx, ty)
    if max(abs(tx - hx), abs(ty - hy)) == 1 and game.obs.rows()[ty][tx] == "+":
        # A closed door next to us: open it, kick it if locked.
        key = DIRS[(tx - hx, ty - hy)]
        m = game.mark()
        game.keys("o" + key)
        settle(game)
        said = game.since(m).text.lower()
        if "locked" in said:
            m = game.mark()
            game.keys("^D" + key if False else "")
            game.press("^D")
            game.press(key)
            settle(game)
            said = said + " | kick: " + game.since(m).text.lower()
        r = Result(False, "stopped", game.since(m))
        if "door" in said and "closed" not in said and "locked" not in said:
            DOOR_TRIES.pop((tx, ty), None)
        return r
    if max(abs(tx - hx), abs(ty - hy)) == 1 and game.obs.rows()[ty][tx] != "+":
        # Next door: a single step is cheaper and certain.
        m = game.mark()
        game.press(DIRS[(tx - hx, ty - hy)])
        settle(game)
        r = Result(game.obs.hero == (tx, ty), "arrived" if game.obs.hero == (tx, ty) else "stopped",
                   game.since(m))
        if r.reason == "stopped" and not game.since(m).moved:
            failed.add((tx, ty))
        return r
    r = travel(game, tx, ty)
    if r.reason == "no_progress" and push_boulder_toward(game, tx, ty):
        r = travel(game, tx, ty)
    if r.reason == "no_progress" and (greedy_step(game, tx, ty) or path_step(game, tx, ty)):
        r = Result(False, "stopped", game.since(game.mark()))
    if r.reason in ("no_progress", "stopped") and "door is closed" in r.outcome.text.lower():
        DOOR_TRIES[(tx, ty)] = DOOR_TRIES.get((tx, ty), 0) + 1
        if DOOR_TRIES[(tx, ty)] <= 4 and open_adjacent_door(game):
            return r
        failed.add((tx, ty))
        return r
    if r.reason == "no_progress" and any(
            game.obs.rows()[hy + dy][hx + dx] in MONSTER_CHARS
            for (dx, dy) in DIRS if 0 <= hx + dx < 80 and 0 <= hy + dy < 21):
        # A monster stands in the way (often a peaceful one): wait a couple of turns,
        # but only three times for the same target.
        WAITS[(tx, ty)] = WAITS.get((tx, ty), 0) + 1
        if WAITS[(tx, ty)] <= 3:
            game.count("s", 2)
            settle(game)
            return r
    if r.reason == "no_progress":
        failed.add((tx, ty))
    if r.reason == "arrived":
        skip.add((tx, ty))
    return r


def dead_ends(game: Game) -> list[tuple[int, int]]:
    """Corridor squares with one walkable neighbour: where hidden passages hide."""
    rows = game.obs.rows()
    out: list[tuple[int, int]] = []
    for y in range(21):
        for x in range(80):
            if rows[y][x] != "#":
                continue
            n = 0
            for dx, dy in DIRS:
                nx, ny = x + dx, y + dy
                if 0 <= nx < 80 and 0 <= ny < 21 and rows[ny][nx] in "#.<>{_^+":
                    n += 1
            if n == 1:
                out.append((x, y))
    return out


def search_at_dead_end(game: Game, done: set[tuple[int, int]]) -> bool:
    """Walk to an unsearched spot next to a lot of unknown space and search there.

    Candidates are reachable floor and corridor squares; the score is the number
    of unknown squares within 3, so walls facing blank map get searched first
    (hidden doors and corridors sit in such walls and dead ends).
    """
    rows = game.obs.rows()
    hx, hy = hero_xy(game)
    best: tuple[int, int, int] | None = None
    for (x, y), d in frontier_dist(game).items():
        if rows[y][x] not in ".#" or any(max(abs(x - a), abs(y - b)) <= 3 for a, b in done):
            continue
        unknown = sum(1 for yy in range(max(0, y - 3), min(21, y + 4))
                      for xx in range(max(0, x - 3), min(80, x + 4)) if rows[yy][xx] == " ")
        if unknown < 10:
            continue
        key = (unknown, -d, 0)
        if best is None or key > (best[0], -best[1], 0):
            best = (unknown, d, x * 100 + y)
    if best is None:
        return False
    tx, ty = best[2] // 100, best[2] % 100
    done.add((tx, ty))
    if (hx, hy) != (tx, ty) and not travel(game, tx, ty).ok:
        return True
    game.count("s", 15)
    settle(game)
    return True


def push_boulder_toward(game: Game, tx: int, ty: int) -> bool:
    """Walk into an adjacent boulder that lies on the way to (tx, ty)."""
    hx, hy = hero_xy(game)
    rows = game.obs.rows()
    before = max(abs(tx - hx), abs(ty - hy))
    for (dx, dy), key in DIRS.items():
        x, y = hx + dx, hy + dy
        if not (0 <= x < 80 and 0 <= y < 21) or rows[y][x] != "`":
            continue
        if max(abs(tx - x), abs(ty - y)) < before:
            game.press(key)
            settle(game)
            return True
    return False


def greedy_step(game: Game, tx: int, ty: int) -> bool:
    """One step to a neighbour that is closer to (tx, ty). Swaps with the pet;
    never steps into a hostile monster, a wall or a boulder."""
    hx, hy = hero_xy(game)
    rows = game.obs.rows()
    cur = max(abs(tx - hx), abs(ty - hy))
    best: tuple[int, str] | None = None
    for (dx, dy), key in DIRS.items():
        x, y = hx + dx, hy + dy
        if not (0 <= x < 80 and 0 <= y < 21):
            continue
        c = rows[y][x]
        if c in " -|`+" or (c in MONSTER_CHARS and not game.obs.fact(x, y) & Fact.PET):
            continue
        d = max(abs(tx - x), abs(ty - y))
        if d < cur and (best is None or d < best[0]):
            best = (d, key)
    if best is None:
        return False
    game.press(best[1])
    settle(game)
    return True


def path_step(game: Game, tx: int, ty: int) -> bool:
    """Take the first step of a walking path to (tx, ty) over known squares, by hand."""
    rows = game.obs.rows()
    hx, hy = hero_xy(game)
    parent: dict[tuple[int, int], tuple[int, int]] = {}
    seen = {(hx, hy)}
    queue = [(hx, hy)]
    head = 0
    while head < len(queue):
        x, y = queue[head]
        head += 1
        if (x, y) == (tx, ty):
            break
        for dx, dy in DIRS:
            nx, ny = x + dx, y + dy
            if not (0 <= nx < 80 and 0 <= ny < 21) or (nx, ny) in seen:
                continue
            c = rows[ny][nx]
            if c in " `" or (c in WALLS and str(game.obs.cell(nx, ny).color) != "brown"):
                continue
            seen.add((nx, ny))
            parent[(nx, ny)] = (x, y)
            queue.append((nx, ny))
    if (tx, ty) not in parent:
        return False
    cur = (tx, ty)
    while parent[cur] != (hx, hy):
        cur = parent[cur]
    key = DIRS[(cur[0] - hx, cur[1] - hy)]
    before = game.obs.hero
    game.press(key)
    settle(game)
    return game.obs.hero != before


def search_here(game: Game, n: int = 15) -> None:
    """Search n turns for hidden passages. Stops early on any interruption."""
    game.count("s", n)
    settle(game)


def adjacent_monsters(game: Game) -> list[tuple[int, int, str]]:
    """Adjacent squares showing a monster that is not the pet or a statue."""
    hx, hy = hero_xy(game)
    rows = game.obs.rows()
    out: list[tuple[int, int, str]] = []
    for (dx, dy), key in DIRS.items():
        x, y = hx + dx, hy + dy
        if not (0 <= x < 80 and 0 <= y < 21):
            continue
        c = rows[y][x]
        if c not in MONSTER_CHARS:
            continue
        f = game.obs.fact(x, y)
        if f & (Fact.PET | Fact.STATUE):
            continue
        out.append((x, y, key))
    return out


def monsters_in_view(game: Game) -> list[tuple[int, int]]:
    """Every map square showing a monster letter, except the pet and statues."""
    rows = game.obs.rows()
    out: list[tuple[int, int]] = []
    for y in range(21):
        for x in range(80):
            if rows[y][x] in MONSTER_CHARS:
                f = game.obs.fact(x, y)
                if not (f & (Fact.PET | Fact.STATUE | Fact.HERO)):
                    out.append((x, y))
    return out


def hp_low(game: Game, frac: float) -> bool:
    st = game.obs.stats
    return st.hp is not None and st.hp_max is not None and st.hp < st.hp_max * frac


def elbereth(game: Game) -> bool:
    """Engrave Elbereth in the dust with a finger. Most monsters will not melee you on it."""
    game.press("E")
    for _ in range(6):
        need = game.need
        if isinstance(need, LineNeed):
            game.type("Elbereth")
            settle(game)
            return True
        if isinstance(need, YnNeed) and "write with" in need.prompt:
            game.press("-")
        elif isinstance(need, YnNeed) and "add to the current" in need.prompt:
            game.press("n")  # overwrite the old engraving
        elif isinstance(need, AckNeed):
            game.ack()
        elif isinstance(need, KeyNeed) and need.kind == "command":
            return False
        else:
            game.cancel()
            return False
    return False


def fight_adjacent(game: Game, max_swings: int = 40) -> tuple[int, list[str]]:
    """Attack hostile monsters next to the hero with F+direction. Skips peacefuls.

    Returns (swings, notes). Stops when no hostile is adjacent or on max_swings.
    """
    swings = 0
    notes: list[str] = []
    while swings < max_swings:
        settle(game)
        if not game.at_command:
            break
        if hp_low(game, 0.3):
            notes.append("hp low, stop swinging")
            break
        mons = adjacent_monsters(game)
        if not mons:
            break
        attacked = False
        for x, y, key in mons:
            raw = look(game, x, y).text
            text = raw.lower()
            if "peaceful" in text:
                notes.append("skip peaceful: " + text[:40])
                continue
            # Floating eyes paralyse and gas spores explode when they die next to you.
            if "floating eye" in text or "gas spore" in text:
                notes.append("leave alone: " + text[:40])
                continue
            # Molds (F) hurt when touched; lichens and shriekers are safe to hit.
            safe_mold = "lichen" in text or "shrieker" in text or ("red mold" in text and not hp_low(game, 0.6))
            if raw.startswith("F") and not safe_mold:
                notes.append("leave mold: " + text[:40])
                continue
            m = game.mark()
            game.keys("F" + key)
            swings += 1
            said = game.since(m).text.replace("\n", " / ")
            notes.append("attack %s: %s -> %s" % (key, text[:30], said[:120]))
            if "You kill" in said or "destroy the" in said:
                hx, hy = hero_xy(game)
                dx, dy = DIRS_REV[key]
                letter = raw[0] if raw else "?"
                KILLS[(hx + dx, hy + dy)] = (game.obs.stats.time or 0, letter)
            attacked = True
            break
        if not attacked:
            break
    return swings, notes


def eat_if_hungry(game: Game) -> bool:
    """Eat a food item from inventory, or a fresh corpse under the hero. True if it ate.

    With no food in the pack, walk to a square where we killed something in
    the last 40 turns (not a kobold: those corpses are poisonous) and eat it.
    """
    h = game.obs.stats.hunger
    if h not in ("Hungry", "Weak", "Fainting"):
        return False
    game.press("e")
    need = game.need
    if isinstance(need, YnNeed) and need.letters:
        game.select(need.letters[0])
        settle(game)
        return True
    if isinstance(need, YnNeed) and "corpse" in need.prompt:
        game.press("y")
        settle(game)
        return True
    settle(game)
    now = game.obs.stats.time or 0
    for (cx, cy), (turn, letter) in sorted(KILLS.items(), key=lambda kv: -kv[1][0]):
        if now - turn > 40 or letter in "kFe":
            continue
        if game.obs.hero == (cx, cy):
            continue
        r = travel(game, cx, cy)
        if not r.ok:
            continue
        game.press("e")
        if isinstance(game.need, YnNeed) and "corpse" in game.need.prompt:
            game.press("y")
            settle(game)
            KILLS.pop((cx, cy), None)
            return True
        game.cancel()
        settle(game)
    return False


def pray(game: Game, state: dict[str, object]) -> str:
    m = game.mark()
    game.press("#")
    game.type("pray")
    need = game.need
    if isinstance(need, YnNeed):
        game.press("y")
    settle(game)
    state["last_pray_turn"] = game.obs.stats.time
    return game.since(m).text


def pray_ok(game: Game, state: dict[str, object], gap: int = 1000) -> bool:
    last = state.get("last_pray_turn")
    now = game.obs.stats.time or 0
    if last is None:
        return now >= 300
    return isinstance(last, int) and now - last >= gap


def eat_fresh_corpse(game: Game) -> bool:
    """Walk to a square where we killed something in the last 20 turns and eat it.

    Only when not hungry: the aim is to bank nutrition while the pack has no food.
    """
    now = game.obs.stats.time or 0
    for (cx, cy), (turn, letter) in sorted(KILLS.items(), key=lambda kv: -kv[1][0]):
        if now - turn > 20 or letter in "kFe":
            continue
        KILLS.pop((cx, cy), None)
        if game.obs.hero != (cx, cy) and not travel(game, cx, cy).ok:
            continue
        game.press("e")
        need = game.need
        if isinstance(need, YnNeed) and "corpse" in need.prompt:
            game.press("y")
            settle(game)
            return True
        game.cancel()  # "What do you want to eat?": no corpse here; never eat pack food here
        settle(game)
    return False


def descend(game: Game) -> bool:
    r = travel_to(game, ">")
    if not r.ok:
        return False
    game.press(">")
    settle(game)
    return True


def dismiss(game: Game) -> None:
    for _ in range(10):
        need = game.need
        if isinstance(need, AckNeed) or (isinstance(need, KeyNeed) and need.kind == "command"):
            break
        if isinstance(need, MenuNeed) and need.mode == "none":
            game.select([])
        elif isinstance(need, AckNeed):
            game.ack()
        else:
            break
    settle(game)
