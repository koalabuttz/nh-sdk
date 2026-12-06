"""dvhk1: dive. Find '>' (explore when unseen), descend, fight what is adjacent.

Stops at Dlvl TARGET, at turn CAP, when the episode closes, or after MAX_STEPS
loop iterations. Re-run to continue; the game keeps its place.
state.json keeps prayer and eating turns, keyed by character.
"""

import json
from collections import deque
from pathlib import Path

from nhsdk import Fact, Game, GameOver, YnNeed, here, settle, travel

TARGET = 60
CAP = 5000
MAX_STEPS = 60
PRAY_GAP = 800                    # turns between prayers we allow ourselves
STATE = Path(__file__).with_name("state.json")
FOOD_WORDS = ("corpse", "food ration", "tripe", "lichen", "egg", "cram",
              "fortune cookie", "apple", "carrot", "lembas", "candy bar")
DIRS: dict[str, tuple[int, int]] = {
    "h": (-1, 0), "l": (1, 0), "k": (0, -1), "j": (0, 1),
    "y": (-1, -1), "u": (1, -1), "b": (-1, 1), "n": (1, 1),
}
Pos = tuple[int, int]


def cell_char(game: Game, x: int, y: int) -> str:
    rows = game.obs.rows()
    if 0 <= y < len(rows) and 0 <= x < len(rows[y]):
        return rows[y][x]
    return " "


def passable(game: Game, x: int, y: int) -> bool:
    ch = cell_char(game, x, y)
    if ch in "|-":
        # walls are gray; an open door is drawn with the same letter in another colour
        return game.obs.cell(x, y).color not in ("gray", "none")
    return ch != " "


def hero_pos(game: Game) -> Pos:
    h = game.obs.hero
    if h is not None:
        return h
    ats = game.obs.find("@")
    return ats[0] if ats else (0, 0)


def bfs(game: Game) -> dict[Pos, int]:
    start = hero_pos(game)
    dist = {start: 0}
    q: deque[Pos] = deque([start])
    while q:
        x, y = q.popleft()
        for dx, dy in DIRS.values():
            nx, ny = x + dx, y + dy
            if (nx, ny) in dist or not (0 <= nx < 79 and 0 <= ny < 21):
                continue
            if passable(game, nx, ny):
                dist[(nx, ny)] = dist[(x, y)] + 1
                q.append((nx, ny))
    return dist


def neighbours(game: Game, x: int, y: int) -> list[str]:
    return [cell_char(game, x + dx, y + dy) for dx, dy in DIRS.values()]


def is_frontier(game: Game, x: int, y: int) -> bool:
    """A square we stand next to, with unknown ground beside it.

    Solid rock is drawn blank too, so a corridor square is a frontier only at
    a dead end (one open neighbour); room floor and doorways with a blank
    neighbour are frontiers (dark rooms, doorways onto unseen corridor).
    """
    return " " in neighbours(game, x, y)


def frontier(game: Game, dist: dict[Pos, int], bad: set[Pos], visited: set[Pos]) -> Pos | None:
    """Nearest square not stood on yet that has unknown ground beside it."""
    for pos, d in sorted(dist.items(), key=lambda kv: kv[1]):
        if d and pos not in bad and pos not in visited and is_frontier(game, *pos):
            return pos
    return None


def door_step(game: Game, dist: dict[Pos, int], tries: dict[Pos, int]) -> bool:
    """Open the nearest closed door ('+') that can be reached; kick it when locked.

    Travel stops in front of a closed door, so the explorer never gets past one
    by itself. Returns True when it sent a command (the caller goes round again).
    """
    hero = hero_pos(game)
    best: tuple[int, Pos, Pos] | None = None
    for door in game.obs.find("+"):
        if tries.get(door, 0) >= 4:
            continue
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (door[0] + dx, door[1] + dy)
            if n in dist and (best is None or dist[n] < best[0]):
                best = (dist[n], door, n)
    if best is None:
        return False
    _, door, n = best
    tries[door] = tries.get(door, 0) + 1
    if n != hero:
        travel(game, n[0], n[1])
        return True
    key = [k for k, v in DIRS.items() if v == (door[0] - hero[0], door[1] - hero[1])]
    if not key:
        return False
    m = game.mark()
    game.press("o")
    game.press(key[0])
    text = game.since(m).text
    if "locked" in text:
        print("kick locked door", door)
        game.press("^D")
        game.press(key[0])
    settle(game)
    print("door", door, ":", game.since(m).text.replace("\n", " | ")[:120])
    return True


def search_spot(game: Game, dist: dict[Pos, int], done: set[Pos]) -> Pos | None:
    """Nearest square where a hidden passage or door may be: a corridor end or bend,
    or a corridor square next to a room wall. Searching finds hidden corridors
    and doors in the eight squares around the hero."""
    for pos, d in sorted(dist.items(), key=lambda kv: kv[1]):
        if pos in done or not d or cell_char(game, *pos) not in "#@":
            continue
        x, y = pos
        opened = sum(1 for dx, dy in DIRS.values() if passable(game, x + dx, y + dy))
        walled = any(cell_char(game, x + dx, y + dy) in "|-" for dx, dy in DIRS.values())
        if opened <= 2 or walled:
            return pos
    return None


def adjacent_foe(game: Game) -> str | None:
    hx, hy = hero_pos(game)
    for key, (dx, dy) in DIRS.items():
        x, y = hx + dx, hy + dy
        ch = cell_char(game, x, y)
        if not (ch.isalpha() or ch in ":;'&") or ch == "@":   # @ is a person: shopkeepers, watch
            continue
        if game.obs.fact(x, y) & (Fact.PET | Fact.STATUE):
            continue
        return key
    return None


def load_state(game: Game) -> dict[str, int]:
    fresh = {"last_pray": -10000, "last_eat": -10000}
    if not STATE.exists():
        return fresh
    data = json.loads(STATE.read_text())
    if data.get("character") != game.character:
        return fresh
    return {"last_pray": int(data.get("last_pray", -10000)),
            "last_eat": int(data.get("last_eat", -10000))}


def save_state(game: Game, st: dict[str, int]) -> None:
    STATE.write_text(json.dumps({"character": game.character, **st}))


def pray(game: Game, st: dict[str, int], why: str) -> None:
    t = game.obs.stats.time or 0
    print("PRAY (%s) T %d" % (why, t))
    m = game.mark()
    game.press("#")
    game.type("pray")
    if isinstance(game.need, YnNeed):
        game.press("y")
    settle(game)
    st["last_pray"] = t
    print("  ", game.since(m).text.replace("\n", " | "))


def eat_here(game: Game, st: dict[str, int]) -> bool:
    t = game.obs.stats.time or 0
    if t - st["last_eat"] < 15:
        return False
    st["last_eat"] = t
    if adjacent_foe(game) is not None:
        return False
    text = here(game).text.lower()
    if not any(w in text for w in FOOD_WORDS) or "for sale" in text or "kobold" in text:
        return False
    print("EAT T", t, ":", text[:70])
    m = game.mark()
    game.press("e")
    if isinstance(game.need, YnNeed):
        game.press("y")   # "There is ... here; eat it?"
    settle(game)
    print("  ", game.since(m).text.replace("\n", " | "))
    return True


def main(game: Game) -> None:
    t0 = game.obs.stats.time or 0
    if t0 >= CAP:
        print("turn cap reached at start: T", t0)
        return
    st = load_state(game)
    if game.at_command and not STATE.exists():
        game.press("i")
        print("INVENTORY:", game.screen().split("\n")[:8])
        game.cancel()
    best = game.obs.stats.depth or 1
    print("start: Dlvl", best, "T", t0, "char", game.character, "hunger", game.obs.stats.hunger)
    done: set[Pos] = set()
    bad: set[Pos] = set()
    visited: set[Pos] = set()
    tries: dict[Pos, int] = {}
    acts: dict[str, int] = {}
    ignore_until = -1
    fails = 0
    passes = 0
    try:
        for _ in range(MAX_STEPS):
            if game.need is None:
                print("episode closed")
                break
            t = game.obs.stats.time or 0
            if t >= CAP:
                print("turn cap reached: T", t)
                break
            depth = game.obs.stats.depth or 0
            if depth > best:
                best = depth
                done, bad, visited, tries = set(), set(), set(), {}
                passes = 0
                print("reached Dlvl", depth, "T", t, "HP", game.obs.stats.hp, "hunger", game.obs.stats.hunger)
            if depth >= TARGET:
                print("target reached")
                break
            if not game.at_command:
                r = settle(game)
                if not r.ok:
                    print("question open, stopping:", r.need)
                    break
                continue
            visited.add(hero_pos(game))
            key = adjacent_foe(game)
            if key is not None and t >= ignore_until:
                acts["fight"] = acts.get("fight", 0) + 1
                game.press(key)
                if isinstance(game.need, YnNeed):
                    game.press("n")               # "Really attack?": peaceful
                    ignore_until = t + 8
                settle(game)
                continue
            hp = game.obs.stats.hp or 0
            hpmax = game.obs.stats.hp_max or 1
            hunger = game.obs.stats.hunger
            gap_ok = t - st["last_pray"] >= PRAY_GAP
            if gap_ok and (hp * 7 <= hpmax or hp < 6):
                pray(game, st, "low HP %d/%d" % (hp, hpmax))
                save_state(game, st)
                continue
            if gap_ok and hunger in ("Weak", "Fainting", "Fainted"):
                pray(game, st, hunger)
                save_state(game, st)
                continue
            if hunger in ("Hungry", "Weak", "Fainting"):
                if eat_here(game, st):
                    save_state(game, st)
                    continue
                reach = bfs(game)
                food = [p for p in game.obs.find("%") if p not in bad and p in reach]
                if food:
                    p = min(food, key=lambda q: reach[q])
                    r = travel(game, p[0], p[1])
                    if r.reason == "no_progress":
                        bad.add(p)
                    continue
            downs = game.obs.find(">")
            if downs:
                r = travel(game, downs[0][0], downs[0][1])
                if r.ok:
                    game.press(">")
                    settle(game)
                    fails = 0
                else:
                    fails += 1
                    if fails > 20:
                        print("cannot reach >, stopping:", r.reason)
                        break
                continue
            dist = bfs(game)
            target = frontier(game, dist, bad, visited)
            if target is None and door_step(game, dist, tries):
                continue
            if target is None:
                if not done:
                    print("no frontier: reachable", len(dist), "visited", len(visited),
                          "bad", len(bad), "T", t)
                spot = search_spot(game, dist, done)
                if spot is None:
                    passes += 1
                    print("searched every spot once on Dlvl", depth, "pass", passes, "T", t)
                    if passes >= 3:
                        break
                    done = set()
                    continue
                done.add(spot)
                travel(game, spot[0], spot[1])
                game.count("s", 20)
                acts["search"] = acts.get("search", 0) + 1
                settle(game)
                continue
            r = travel(game, target[0], target[1])
            acts[r.reason] = acts.get(r.reason, 0) + 1
            if r.reason == "no_progress":
                bad.add(target)
                fails += 1
                if fails > 80:
                    print("stuck, stopping")
                    break
    except GameOver:
        print("game over")
    save_state(game, st)
    print("actions:", dict(acts))
    print("end: Dlvl", game.obs.stats.depth, "best", best, "T", game.obs.stats.time,
          "HP", game.obs.stats.hp, "/", game.obs.stats.hp_max, "hunger", game.obs.stats.hunger)
