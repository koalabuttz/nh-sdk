"""b4hk4 play loop.

Each step: answer blocking windows, pray or eat when weak, fight a hostile
that is next to the hero (peacefuls are skipped after farlook), rest when
hurt, go down when the hero is strong enough for the level, otherwise explore
toward the nearest unexplored edge. Stops after STEPS steps or on a question
the loop does not answer.
"""

from __future__ import annotations

import json
import re
from collections import deque
from pathlib import Path

from nhsdk import Game, MenuNeed, YnNeed, settle, travel, travel_to, look
from nhsdk.wire import Fact

STATE = Path(__file__).with_name("state.json")
STEPS = 400
MAP_W = 80
MAP_H = 21
DIRS: dict[str, tuple[int, int]] = {
    "h": (-1, 0), "j": (0, 1), "k": (0, -1), "l": (1, 0),
    "y": (-1, -1), "u": (1, -1), "b": (-1, 1), "n": (1, 1),
}
ORTHO = [(-1, 0), (1, 0), (0, -1), (0, 1)]
WALLS = " -|"
PRAY_MIN_TURN = 300
PRAY_GAP = 900
PRAY_GAP_CRITICAL = 300
SAFE_CORPSES = ("newt", "jackal", "coyote", "fox", "rat", "gnome", "lichen", "grid bug", "hill orc", "goblin")


def load(game: Game) -> dict[str, object]:
    st: dict[str, object] = {}
    if STATE.exists():
        st = json.loads(STATE.read_text())
    if st.get("character") != game.character:
        st = {"character": game.character, "last_prayer": None}
    return st


def save(st: dict[str, object]) -> None:
    STATE.write_text(json.dumps(st))


def pray(game: Game) -> str:
    m = game.mark()
    game.press("#")
    game.type("pray")
    if isinstance(game.need, YnNeed):
        game.press("y")
    settle(game)
    return game.since(m).text


def _unused() -> None:
    pass


def food_letter(game: Game) -> str | None:
    game.press("i")
    letter: str | None = None
    rows = game.menu_rows()
    for row in rows:
        if "food ration" in row.text and row.key is not None:
            letter = chr(row.key)
    if isinstance(game.need, MenuNeed) or not game.at_command:
        game.cancel()
    settle(game)
    return letter


def eat(game: Game) -> str:
    letter = food_letter(game)
    if letter is None:
        return "no food ration found"
    m = game.mark()
    game.press("e")
    need = game.need
    if isinstance(need, YnNeed) and letter in (need.letters or ""):
        game.press(letter)
    else:
        game.cancel()
    settle(game)
    return game.since(m).text


def eat_corpse(game: Game, st: dict[str, object], turn: int) -> bool:
    info = st.get("corpse")
    if not isinstance(info, dict):
        return False
    if turn - int(str(info["turn"])) > 40:
        return False
    name = str(info["name"])
    if not any(word in name for word in SAFE_CORPSES):
        st["corpse"] = None
        return False
    x, y = int(str(info["x"])), int(str(info["y"]))
    if game.obs.cell(x, y).char != "%":
        return False
    if game.obs.hero != (x, y):
        r = travel(game, x, y)
        if r.reason != "arrived":
            return False
    m = game.mark()
    game.press("e")
    need = game.need
    if isinstance(need, YnNeed) and "eat" in need.prompt:
        game.press("y")
    else:
        game.cancel()
        return False
    settle(game)
    print(game.since(m).text)
    st["corpse"] = None
    return True


def hostiles_adjacent(game: Game) -> list[tuple[str, int, int, str]]:
    obs = game.obs
    hero = obs.hero
    out: list[tuple[str, int, int, str]] = []
    if hero is None:
        return out
    hx, hy = hero
    for key, (dx, dy) in DIRS.items():
        x, y = hx + dx, hy + dy
        if not (0 <= x < MAP_W and 0 <= y < MAP_H):
            continue
        c = obs.cell(x, y).char
        if c == "I" or not (c.isalpha() or c in "@&':;~"):
            continue
        if obs.fact(x, y) & (Fact.PET | Fact.STATUE):
            continue
        out.append((key, x, y, c))
    return out


def frontier(rows: list[str], start: tuple[int, int], bad: set[tuple[int, int]],
             visited: set[tuple[int, int]]) -> tuple[int, int] | None:
    # Rock that was never seen is also a blank, so a corridor cell always
    # looks like it has unexplored neighbours. A cell the hero has stood on
    # has shown its neighbours, so only unvisited cells are targets.
    seen = {start}
    q: deque[tuple[int, int]] = deque([start])
    while q:
        x, y = q.popleft()
        if (x, y) != start and (x, y) not in bad and (x, y) not in visited:
            for dx, dy in DIRS.values():
                nx, ny = x + dx, y + dy
                if 0 <= nx < MAP_W and 0 <= ny < MAP_H and rows[ny][nx] == " ":
                    return (x, y)
        # Diagonal corridors are common; a target the game will not route to
        # fails once and is then never chosen again (visited).
        for dx, dy in DIRS.values():
            nx, ny = x + dx, y + dy
            if 0 <= nx < MAP_W and 0 <= ny < MAP_H and (nx, ny) not in seen:
                if walkable(rows, nx, ny):
                    seen.add((nx, ny))
                    q.append((nx, ny))
    return None


def mid_corridor(rows: list[str], x: int, y: int) -> bool:
    # A corridor square with exactly two walkable neighbours: it cannot be
    # a place where the unknown starts. Dead ends and junctions can be.
    if rows[y][x] != "#":
        return False
    n = sum(1 for dx, dy in DIRS.values() if walkable(rows, x + dx, y + dy))
    return n == 2


def cell_at(rows: list[str], x: int, y: int) -> str:
    if 0 <= x < MAP_W and 0 <= y < MAP_H:
        return rows[y][x]
    return " "


def walkable(rows: list[str], x: int, y: int) -> bool:
    # An open door is drawn as | in a horizontal wall or - in a vertical one.
    # A wall drawn the same way has walls on both sides along its line.
    ch = rows[y][x]
    if ch == " ":
        return False
    if ch == "|":
        return cell_at(rows, x, y - 1) not in "-|" and cell_at(rows, x, y + 1) not in "-|"
    if ch == "-":
        return cell_at(rows, x - 1, y) not in "-|" and cell_at(rows, x + 1, y) not in "-|"
    return ch not in WALLS


def dead_end(rows: list[str], searched: list[str], depth: int) -> tuple[int, int] | None:
    # Where a hidden passage most likely is: a corridor square with one
    # walkable neighbour (a dead end), else the corridor or floor square with
    # the most unknown neighbours. Each square is searched once per depth.
    best: tuple[int, int] | None = None
    best_score = 0
    for y in range(MAP_H):
        for x in range(MAP_W):
            if rows[y][x] not in "#." or "%d:%d,%d" % (depth, x, y) in searched:
                continue
            walk_n = sum(1 for dx, dy in DIRS.values() if walkable(rows, x + dx, y + dy))
            unk = sum(1 for dx, dy in DIRS.values() if cell_at(rows, x + dx, y + dy) == " ")
            # A wall with unknown rock behind it may hide a door: count it too.
            unk += sum(1 for dx, dy in DIRS.values()
                       if cell_at(rows, x + dx, y + dy) in "|-"
                       and cell_at(rows, x + 2 * dx, y + 2 * dy) == " ")
            if rows[y][x] == "#" and walk_n == 1:
                return (x, y)
            if unk >= 2 and unk > best_score:
                best, best_score = (x, y), unk
    return best


def door_adjacent(game: Game) -> str | None:
    obs = game.obs
    hero = obs.hero
    if hero is None:
        return None
    hx, hy = hero
    for key, (dx, dy) in DIRS.items():
        x, y = hx + dx, hy + dy
        if 0 <= x < MAP_W and 0 <= y < MAP_H and obs.cell(x, y).char == "+":
            return key
    return None


def resolve(game: Game) -> bool:
    need = game.need
    if isinstance(need, YnNeed) and "vapor" in need.prompt:
        game.press("n")
    else:
        game.cancel()
    return settle(game).ok


def main(game: Game) -> None:
    st = load(game)
    bad: set[tuple[int, int]] = set()
    visited: set[tuple[int, int]] = set()
    depth = game.obs.stats.depth
    fights = 0
    nothing = 0
    stop_reason = "steps used"
    for step in range(STEPS):
        if not game.at_command:
            r = settle(game)
            if not r.ok and not resolve(game):
                stop_reason = "a question is open: " + r.reason
                break
        s = game.obs.stats
        turn = s.time or 0
        hp, hpmax = s.hp or 0, s.hp_max or 1
        last = st.get("last_prayer")
        critical = hp * 7 <= hpmax or hp <= 5
        # A hunger prayer must not use up the prayer that saves the hero in a
        # fight (life 3 died 98 turns after a Weak prayer), so it waits longer.
        gap = PRAY_GAP_CRITICAL if critical else PRAY_GAP
        can_pray = turn >= PRAY_MIN_TURN and (last is None or turn - int(str(last)) > gap)
        # Hungry alone did not get a fix from prayer in play (T1216 vs T2572);
        # Weak and Fainting did (T1824).
        starving = s.hunger in ("Weak", "Fainting")
        if can_pray and (critical or starving):
            print("PRAY at T:%d hp %d/%d hunger %s" % (turn, hp, hpmax, s.hunger))
            print(pray(game))
            st["last_prayer"] = turn
            continue
        corpse = st.get("corpse")
        if (isinstance(corpse, dict) and s.hunger != "Satiated" and turn - int(str(corpse["turn"])) <= 20
                and st.get("eat_turn") != turn):
            # A fresh safe kill: eat it now, before it rots, whatever the hunger.
            st["eat_turn"] = turn
            if eat_corpse(game, st, turn):
                continue
        if s.hunger in ("Hungry", "Weak", "Fainting") and st.get("eat_turn") != turn and not st.get("no_food"):
            print("EAT at T:%d hunger %s" % (turn, s.hunger))
            st["eat_turn"] = turn
            out = eat(game)
            print(out)
            if "no food" in out:
                st["no_food"] = True
            continue
        adj = hostiles_adjacent(game)
        if adj:
            attacked = False
            for key, x, y, ch in adj:
                text = look(game, x, y).text
                if "peaceful" in text or "tame" in text:
                    continue
                if "mold" in text:
                    continue  # passive: hitting it burns you
                print("FIGHT %s at %d,%d (%s) hp %d/%d" % (text.strip(), x, y, ch, hp, hpmax))
                c = game.log.cursor
                game.keys("F" + key)
                fights += 1
                for m in game.log.since(c):
                    if m.text.startswith("You kill") or m.text.startswith("You destroy"):
                        st["corpse"] = {"x": x, "y": y, "turn": turn, "name": text.strip().split("  ", 1)[-1]}
                attacked = True
                break
            if attacked:
                continue
        if hpmax and hp * 2 < hpmax and not adj:
            game.count("s", 20)
            continue
        xl = s.xl or 1
        d = s.depth or 1
        want_down = xl >= d + 1 or (not frontier(game.obs.rows(), game.obs.hero or (0, 0), bad, visited))
        if want_down and game.obs.find(">"):
            r = travel_to(game, ">")
            if r.reason == "arrived":
                game.press(">")
                print("DESCEND from Dlvl %s to %s, T:%d xl %d hp %d/%d" % (d, game.obs.stats.depth, turn, xl, hp, hpmax))
                bad.clear()
                visited.clear()
                continue
            print("travel to > stopped: %s" % r.reason)
            continue
        hero = game.obs.hero
        if hero is None:
            stop_reason = "no hero on screen"
            break
        visited.add(hero)
        tgt = frontier(game.obs.rows(), hero, bad, visited)
        if tgt is None and bad:
            # Targets that failed earlier (a pet, a boulder) may work now.
            # Visited cells stay visited: clearing them made the hero walk
            # back and forth between corridor squares for 400 steps.
            bad.clear()
            tgt = frontier(game.obs.rows(), hero, bad, visited)
        if tgt is None:
            door = door_adjacent(game)
            if door is not None:
                game.press(door)
                print("open door " + door)
                continue
            if want_down or not game.obs.find(">"):
                nothing += 1
                if nothing > 12:
                    stop_reason = "nothing left to explore after 12 searches"
                    break
                searched = st.setdefault("searched", [])
                assert isinstance(searched, list)
                de = dead_end(game.obs.rows(), [str(v) for v in searched], depth or 0)
                if de is not None:
                    searched.append("%d:%d,%d" % (depth or 0, de[0], de[1]))
                    r = travel(game, de[0], de[1])
                    print("DEAD END %s: %s, searching" % (de, r.reason))
                    if r.reason == "arrived":
                        game.count("s", 15)
                    continue
                print("nothing left to explore, searching")
                game.count("s", 10)
                bad.clear()
                continue
        if tgt is None:
            continue
        r = travel(game, tgt[0], tgt[1])
        print("TRAVEL hero %s -> %s: %s T:%s" % (hero, tgt, r.reason, game.obs.stats.time))
        if r.reason == "no_progress":
            # Travel refuses to route past the pet in a corridor. Step toward
            # the target by hand: moving into the pet swaps places.
            sx = (tgt[0] > hero[0]) - (tgt[0] < hero[0])
            sy = (tgt[1] > hero[1]) - (tgt[1] < hero[1])
            step_key = next((k for k, dd in DIRS.items() if dd == (sx, sy)), None)
            if step_key is not None and game.obs.cell(hero[0] + sx, hero[1] + sy).char not in WALLS:
                game.press(step_key)
                print("  manual step " + step_key)
            bad.add(tgt)
            visited.add(tgt)  # never a target again on this level
        if game.obs.stats.depth != depth:
            print("depth now %s" % game.obs.stats.depth)
            depth = game.obs.stats.depth
            bad.clear()
            visited.clear()
    save(st)
    s = game.obs.stats
    print("STOP: %s | Dlvl %s xl %s hp %s/%s T:%s fights %d" % (
        stop_reason, s.depth, s.xl, s.hp, s.hp_max, s.time, fights))
    print("last messages:", [m.text for m in game.log.last(8)])
    print(game.screen())
