"""schk1 life script: create the Valkyrie if needed, then dive.

Run: nhsdk run schk1 bots/schk1/play.py
Each run plays about CHUNK game turns (or until the 5000-turn cap / death),
so one life takes a handful of runs.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from nhsdk import (
    AckNeed,
    Fact,
    Game,
    GameOver,
    MenuNeed,
    YnNeed,
    look,
    settle,
    travel,
    travel_to,
)

STATE = Path(__file__).with_name("state.json")
CAP = 5000
ELBERETH = False  # unverified in play: off until a run shows the engraving works
CHUNK = 5000
MAX_ITER = 4000

DIRS: list[tuple[int, int]] = [
    (-1, -1), (0, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (0, 1), (1, 1),
]
KEY: dict[tuple[int, int], str] = {
    (-1, -1): "y", (0, -1): "k", (1, -1): "u", (-1, 0): "h",
    (1, 0): "l", (-1, 1): "b", (0, 1): "j", (1, 1): "n",
}


def create(game: Game) -> None:
    """Human lawful female Valkyrie; tutorial declined."""
    for _ in range(40):
        if game.at_command:
            return
        need = game.need
        if isinstance(need, YnNeed):
            if "Shall I pick" in game.screen():
                game.press("n")
                continue
            print("create: unknown question", need.prompt)
            return
        if isinstance(need, MenuNeed):
            rows = [r.text.lower() for r in game.menu_rows() if r.selectable]
            if any("no, just start play" in r for r in rows):
                game.select("No, just start play")
            elif any("valkyrie" in r for r in rows):
                game.select("Valkyrie")
            elif any(r.startswith("human") for r in rows):
                game.select("Human")
            elif any(r.startswith("female") for r in rows):
                game.select("Female")
            elif any(r.startswith("lawful") for r in rows):
                game.select("Lawful")
            elif any("start game" in r for r in rows):
                game.select("Yes; start game")
            else:
                print("create: unknown menu", rows)
                game.cancel()
            continue
        if isinstance(need, AckNeed):
            game.ack()
            continue
        print("create: unexpected", need)
        return


def trace(st: dict[str, Any], line: str) -> None:
    """Keep the last decisions; printed at the end of the run."""
    tail: list[str] = st.setdefault("trace_tail", [])
    tail.append(line)
    del tail[:-15]


def clear(game: Game) -> None:
    """Dismiss --More-- and windows until the command prompt; never answer a question."""
    for _ in range(30):
        if game.at_command:
            return
        if isinstance(game.need, AckNeed):
            game.ack()
            continue
        r = settle(game)
        if r.ok:
            return
        game.cancel()


def flee_step(game: Game, hostiles: list[tuple[int, int]]) -> bool:
    """One step to the open neighbour farthest from the adjacent hostiles."""
    hero = game.obs.hero
    if hero is None:
        return False
    rows = game.obs.rows()
    best: tuple[int, int] | None = None
    best_d = -1
    for dx, dy in DIRS:
        x, y = hero[0] + dx, hero[1] + dy
        if not (0 <= x < 80 and 0 <= y < 21) or rows[y][x] not in ".#<>":
            continue
        if any(h == (x, y) for h in hostiles):
            continue
        d = min(max(abs(x - hx), abs(y - hy)) for hx, hy in hostiles)
        if d > best_d:
            best, best_d = (x, y), d
    if best is None or best_d < 2:
        return False
    key = KEY[(best[0] - hero[0], best[1] - hero[1])]
    m = game.mark()
    game.press(key)
    clear(game)
    return game.since(m).took_time is True


def hostiles_adjacent(game: Game) -> list[tuple[int, int]]:
    hero = game.obs.hero
    if hero is None:
        return []
    hx, hy = hero
    rows = game.obs.rows()
    pets = set(game.obs.where(Fact.PET))
    out: list[tuple[int, int]] = []
    for dx, dy in DIRS:
        x, y = hx + dx, hy + dy
        if not (0 <= x < 80 and 0 <= y < 21):
            continue
        c = rows[y][x]
        if not (c.isalpha() or c in ":;&'~"):
            continue  # '@' is never attacked: in Minetown the watch is human and peaceful
        if c == "e":
            continue  # floating eye: meleeing it paralyses the hero
        if (x, y) in pets:
            continue
        if game.obs.fact(x, y) & Fact.STATUE:
            continue
        if "peaceful" in look(game, x, y).text.lower():
            continue
        out.append((x, y))
    return out


def fight(game: Game, x: int, y: int, st: dict[str, Any], depth: int, turn: int) -> None:
    hero = game.obs.hero
    if hero is None:
        return
    key = KEY[(x - hero[0], y - hero[1])]
    m = game.mark()
    game.press(key)
    if isinstance(game.need, YnNeed):
        game.cancel()  # "Really attack?" (a peaceful one): do not
    clear(game)
    text = game.since(m).text
    if "You kill" in text or "You destroy" in text:
        st["fresh"] = {"depth": depth, "x": x, "y": y, "turn": turn}


def eat(game: Game, floor_ok: bool) -> bool:
    """Eat from the pack (food ration, letter d), or (floor_ok only) a fresh corpse here."""
    before = game.obs.stats.time or 0
    game.press("e")
    for _ in range(4):
        if game.at_command:
            break
        text = game.screen()
        if "eat it" in text:
            game.press("y" if floor_ok and "corpse" in text else "n")
        elif "What do you want to eat" in text:
            game.press("d")
        else:
            clear(game)
            break
    clear(game)
    after = game.obs.stats.time or 0
    if after <= before:
        print("EAT failed:", game.last.messages[-1:] if game.last else "no last")
    return after > before


def engrave_elbereth(game: Game) -> bool:
    """Engrave Elbereth in the dust with a finger. True when it took a turn."""
    before = game.obs.stats.time or 0
    game.press("E")
    for _ in range(4):
        if game.at_command:
            break
        text = game.screen()
        if "write with" in text:
            game.press("-")
        elif "add to the current" in text:
            game.press("n")
        elif "write in the dust" in text:
            game.type("Elbereth")
            break
        else:
            break
    clear(game)
    return (game.obs.stats.time or 0) > before


def pray(game: Game, st: dict[str, Any]) -> None:
    m = game.mark()
    game.press("#")
    game.type("pray")
    if isinstance(game.need, YnNeed):
        game.press("y")
    clear(game)
    st["pray_turn"] = game.obs.stats.time or 0
    print("PRAY:", game.since(m).text.replace("\n", " | ")[:300])


def door_like(rows: list[str], x: int, y: int) -> bool:
    """An open door in a wall: floor or corridor on one side, unknown on the other."""
    for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
        a = (x - dx, y - dy)
        b = (x + dx, y + dy)
        if not (0 <= a[0] < 80 and 0 <= a[1] < 21 and 0 <= b[0] < 80 and 0 <= b[1] < 21):
            continue
        if rows[a[1]][a[0]] in ".#@" and rows[b[1]][b[0]] == " ":
            return True
    return False


def frontier(game: Game, visited: set[tuple[int, int]],
             seen: set[tuple[int, int]]) -> list[tuple[int, int]]:
    """Known passable cells next to a blank cell the hero has never stood beside."""
    rows = game.obs.rows()
    hero = game.obs.hero or (0, 0)
    out: list[tuple[int, int]] = []
    for y in range(21):
        for x in range(80):
            c = rows[y][x]
            if c == " " or (x, y) in visited:
                continue
            if c in "|-" and not door_like(rows, x, y):
                continue
            for dx, dy in DIRS:
                nx, ny = x + dx, y + dy
                if (0 <= nx < 80 and 0 <= ny < 21 and rows[ny][nx] == " "
                        and (nx, ny) not in seen):
                    out.append((x, y))
                    break

    def key(p: tuple[int, int]) -> tuple[int, int, int]:
        d = max(abs(p[0] - hero[0]), abs(p[1] - hero[1]))
        e = (p[0] - hero[0]) ** 2 + (p[1] - hero[1]) ** 2
        return (0 if rows[p[1]][p[0]] == "+" else 1, d, e)

    out.sort(key=key)
    return out


def search_spots(game: Game, searched: set[tuple[int, int]]) -> list[tuple[tuple[int, int], list[tuple[int, int]]]]:
    """Places to search, nearest first: (spot, cells the search covers).

    Corridor dead ends; floor beside a wall with unknown rock behind it; and
    doorways (open doors) with unknown ground beyond them.
    """
    rows = game.obs.rows()
    out: list[tuple[tuple[int, int], list[tuple[int, int]]]] = []

    def ch(x: int, y: int) -> str:
        return rows[y][x] if 0 <= x < 80 and 0 <= y < 21 else " "

    for y in range(1, 20):
        for x in range(1, 79):
            c = ch(x, y)
            if (x, y) in searched:
                continue
            if c in "#@":
                known = sum(1 for dx, dy in DIRS if ch(x + dx, y + dy) != " ")
                if known <= 2:
                    out.append(((x, y), [(x, y)]))
            elif c in ".@":
                marks = [(x, y)]
                for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
                    wx, wy = x + dx, y + dy
                    if ch(wx, wy) in "|-" and (wx, wy) not in searched and ch(wx + dx, wy + dy) == " ":
                        marks.append((wx, wy))
                if len(marks) > 1:
                    out.append(((x, y), marks))
            elif c in "|-":
                for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
                    if ch(x - dx, y - dy) in ".@#" and ch(x + dx, y + dy) == " ":
                        marks = [(x, y)] + [(x + ex, y + ey) for ex, ey in DIRS
                                            if ch(x + ex, y + ey) == " "]
                        out.append(((x, y), marks))
                        break
    hero = game.obs.hero or (0, 0)
    out.sort(key=lambda t: (t[0][0] - hero[0]) ** 2 + (t[0][1] - hero[1]) ** 2)
    return out


def load_state(game: Game) -> dict[str, Any]:
    st: dict[str, Any] = {}
    if STATE.exists():
        st = json.loads(STATE.read_text())
    if st.get("character") != game.character:
        st = {"character": game.character, "pray_turn": -100000,
              "visited": {}, "down": {}}
    return st


def save_state(st: dict[str, Any]) -> None:
    STATE.write_text(json.dumps(st))


def play(game: Game, st: dict[str, Any], stop_turn: int) -> str:
    visited_all: dict[str, list[list[int]]] = st["visited"]
    seen_all: dict[str, list[list[int]]] = st.setdefault("seen", {})
    down_all: dict[str, list[int]] = st["down"]
    searched_all: dict[str, list[list[int]]] = st.setdefault("searched", {})
    stall: dict[tuple[int, int, int], int] = {}
    door_tries: dict[tuple[int, int, int], int] = {}
    last_depth = -1
    last_turn = -1
    idle = 0
    for _ in range(MAX_ITER):
        clear(game)
        s = game.obs.stats
        turn = s.time or 0
        depth = s.depth or 0
        hp = s.hp or 0
        hpmax = s.hp_max or 1
        if turn >= CAP:
            return "cap"
        if turn >= stop_turn:
            return "chunk"
        if depth != last_depth:
            print("DLVL %d T:%d XL:%s HP:%d/%d" % (depth, turn, s.xl, hp, hpmax))
            last_depth = depth
        if turn == last_turn:
            idle += 1
            if idle > 60:
                return "stuck"
        else:
            idle = 0
            last_turn = turn
        hero = game.obs.hero
        if hero is None:
            game.press("^L")
            continue
        dkey = str(depth)
        visited_all.setdefault(dkey, [])
        searched_all.setdefault(dkey, [])
        visited = {(p[0], p[1]) for p in visited_all.get(dkey, [])}
        seen = {(p[0], p[1]) for p in seen_all.get(dkey, [])}
        for dx, dy in DIRS + [(0, 0)]:
            seen.add((hero[0] + dx, hero[1] + dy))
        seen_all[dkey] = [[p[0], p[1]] for p in seen]

        hunger = str(s.hunger or "")
        pray_turn = int(st["pray_turn"])
        can_pray = turn - pray_turn >= 1000
        if hp <= max(5, hpmax // 7) and can_pray:
            pray(game, st)
            save_state(st)
            continue
        if hunger in ("Hungry", "Weak", "Fainting") and turn >= int(st.get("no_food_until", 0)):
            fresh = st.get("fresh")
            if fresh and fresh["depth"] == depth and turn - int(fresh["turn"]) <= 30:
                fx, fy = int(fresh["x"]), int(fresh["y"])
                if hero == (fx, fy):
                    if eat(game, floor_ok=True):
                        st["fresh"] = None
                        continue
                    st["fresh"] = None
                else:
                    travel(game, fx, fy)
                    continue
            gap = 500  # a prayer too soon angers the god (seed 136: "Farvel level 4", then death)
            if hunger in ("Weak", "Fainting") and turn - pray_turn >= gap:
                print("weak: praying for food at T:%d" % turn)
                pray(game, st)
                save_state(st)
                continue
            if eat(game, floor_ok=False):
                continue
            print("no food at T:%d" % turn)
            st["no_food_until"] = turn + 40
            continue

        adj = hostiles_adjacent(game)
        hit = hp < int(st.get("last_hp", hp))
        if hit and not adj and hero is not None:
            rows = game.obs.rows()
            box = [rows[hero[1] + dy][hero[0] - 1 : hero[0] + 2] for dy in (-1, 0, 1)
                   if 0 <= hero[1] + dy < 21]
            trace(st, "hit, no adjacent monster; 3x3 %s" % box)
        st["last_hp"] = hp
        blind = any("Blind" in c.text for c in game.obs.conditions)
        if hit and not adj:
            # Hit by something not drawn (blind, or a ghost, which is a blank cell):
            # swing at each side in turn.
            d = DIRS[int(st.get("blind_i", 0)) % 8]
            st["blind_i"] = int(st.get("blind_i", 0)) + 1
            trace(st, "blind swing %s T:%d hp %d" % (d, turn, hp))
            game.keys("F" + KEY[d])
            clear(game)
            st["last_hp"] = hp
            continue
        here = [hero[0], hero[1], depth]
        if st.get("elb") and hp >= hpmax * 0.8:
            st["elb"] = None
        if ELBERETH and adj and hp < hpmax * 0.4:
            if st.get("elb") == here:
                trace(st, "elbereth rest T:%d hp %d" % (turn, hp))
                game.keys("ms")
                clear(game)
                continue
            if engrave_elbereth(game):
                st["elb"] = here
                trace(st, "engraved Elbereth T:%d hp %d" % (turn, hp))
                continue
        if adj:
            trace(st, "fight %s T:%d hp %d" % (adj[0], turn, hp))
            fight(game, adj[0][0], adj[0][1], st, depth, turn)
            continue

        if hp < hpmax * 0.6:
            game.count("s", 20)
            continue

        xl = int(s.xl or 1)
        ready = xl >= depth - 2 or turn >= 3000
        if not ready and not frontier(game, visited, seen):
            ready = True  # nothing left here to explore: go on
        down = down_all.get(dkey)
        if ready and down is not None and list(hero) == down:
            if hp < hpmax * 0.8:
                game.count("s", 20)
                continue
            before = depth
            game.press(">")
            clear(game)
            if (game.obs.stats.depth or 0) == before:
                print("no stairs at", down, "; forgetting it")
                down_all.pop(dkey, None)
            continue

        stairs = game.obs.find(">")
        if stairs and ready and turn >= int(st.get("stairs_block", {}).get(dkey, 0)):
            tx, ty = stairs[0]
            down_all[dkey] = [tx, ty]
            r = travel(game, tx, ty)
            if r.reason == "no_progress":
                print("travel to > no progress; exploring for 300 turns")
                st.setdefault("stairs_block", {})[dkey] = turn + 300
            continue

        rows = game.obs.rows()
        cands = frontier(game, visited, seen)
        if cands:
            tx, ty = cands[0]
            trace(st, "frontier %s from %s T:%d" % ((tx, ty), hero, turn))
            key = (depth, tx, ty)
            stall[key] = stall.get(key, 0) + 1
            if stall[key] > 25:
                visited_all[dkey].append([tx, ty])
                continue
            if rows[ty][tx] == "+":
                # A closed door: stand orthogonally next to it and walk in (autoopen).
                orth = [(tx + dx, ty + dy) for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0))]
                ok = [p for p in orth if rows[p[1]][p[0]] not in " +|-"]
                if hero in orth:
                    dkey3 = (depth, tx, ty)
                    door_tries[dkey3] = door_tries.get(dkey3, 0) + 1
                    if door_tries[dkey3] > 8:
                        visited_all[dkey].append([tx, ty])
                        continue
                    ddx, ddy = tx - hero[0], ty - hero[1]
                    game.press(KEY[(ddx, ddy)])
                    clear(game)
                    last = game.last
                    if last is not None and "closed" in last.text.lower():
                        game.press("o")
                        game.press(KEY[(ddx, ddy)])
                        clear(game)
                        last = game.last
                    if last is not None and "locked" in last.text.lower():
                        # Never kick: a locked door may be a shop's, and the shopkeeper kills.
                        visited_all[dkey].append([tx, ty])
                    continue
                if not ok:
                    visited_all[dkey].append([tx, ty])
                    continue
                best = min(ok, key=lambda p: (p[0] - hero[0]) ** 2 + (p[1] - hero[1]) ** 2)
                r = travel(game, best[0], best[1])
                if r.reason == "no_progress":
                    visited_all[dkey].append([tx, ty])
                continue
            r = travel(game, tx, ty)
            if r.reason == "arrived":
                visited_all[dkey].append([tx, ty])
            elif r.reason == "no_progress":
                # One refusal can be a monster in the way; give up after three.
                nf = st.setdefault("nofail", {})
                k2 = "%s,%d,%d" % (dkey, tx, ty)
                nf[k2] = int(nf.get(k2, 0)) + 1
                if nf[k2] >= 3:
                    visited_all[dkey].append([tx, ty])
            continue

        # Nothing left to see: search at dead ends, then beside walls that have
        # unknown rock behind them.  One spot at a time, each searched once.
        searched = {(p[0], p[1]) for p in searched_all.get(dkey, [])}
        spots = search_spots(game, searched)
        if not spots and int(st.get("pass" + dkey, 0)) < 8:
            # Searching is random: go over the same places again.
            st["pass" + dkey] = int(st.get("pass" + dkey, 0)) + 1
            searched_all[dkey] = []
            st["spot_tries"] = {}
            print("second search pass on Dlvl", depth, "pass", st["pass" + dkey])
            continue
        if not spots:
            if not st.get("mapshown" + dkey):
                st["mapshown" + dkey] = True
                print(game.screen(full=True))
            print("exhausted Dlvl", depth, "at T:%d; searching again" % turn)
            searched_all[dkey] = []
            st["spot_tries"] = {}
            st["pass" + dkey] = 0
            game.count("s", 30)
            continue
        spot, marks = spots[0]
        tries = st.setdefault("spot_tries", {})
        tk = "%s,%d,%d" % (dkey, spot[0], spot[1])
        tries[tk] = int(tries.get(tk, 0)) + 1
        if tries[tk] > 6 and hero != spot:
            # Travelled to it again and again without searching: give up on it.
            for mx, my in marks + [spot]:
                searched_all[dkey].append([mx, my])
            continue
        trace(st, "spot %s from %s T:%d" % (spot, hero, turn))
        if hero == spot:
            print("searching at", spot, "on Dlvl", depth)
            game.count("s", 15)
            for mx, my in marks + [spot]:
                searched_all[dkey].append([mx, my])
        else:
            r = travel(game, spot[0], spot[1])
            if r.reason == "no_progress":
                for mx, my in marks:
                    searched_all[dkey].append([mx, my])
        continue
    return "iterations"


def main(game: Game) -> None:
    st = load_state(game)
    if not game.at_command:
        create(game)
    clear(game)
    if not st.get("inv_printed"):
        game.press("i")
        print("INVENTORY:", game.text()[:500].replace("\n", " | "))
        clear(game)
        st["inv_printed"] = True
    st["character"] = game.character
    s = game.obs.stats
    print("START T:%s Dlvl:%s XL:%s HP:%s/%s" % (s.time, s.depth, s.xl, s.hp, s.hp_max))
    start = s.time or 0
    try:
        why = play(game, st, start + CHUNK)
    except GameOver:
        print("GAME OVER")
        print(game.ending)
        for line in st.get("trace_tail", []):
            print("  >", line)
        STATE.unlink(missing_ok=True)
        return
    save_state(st)
    for line in st.get("trace_tail", []):
        print("  >", line)
    s = game.obs.stats
    print("END(%s) T:%s Dlvl:%s XL:%s HP:%s/%s" % (why, s.time, s.depth, s.xl, s.hp, s.hp_max))
