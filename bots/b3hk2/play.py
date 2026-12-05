"""b3hk2: a basic dive script. Run with: nhsdk run b3hk2 bots/b3hk2/play.py

One loop: settle prompts, pray or eat when needed, fight an adjacent hostile,
rest when hurt, take visible down stairs when healthy, otherwise walk to the
nearest frontier (known floor next to unknown) and search dead ends.
"""

from __future__ import annotations

import json
from collections import deque
from pathlib import Path

from nhsdk import (
    AckNeed, Fact, Game, GameOver, MenuNeed, PositionNeed, YnNeed, here, settle,
    travel, travel_to,
)

ITERS = 400          # loop iterations per run
KICK_LIMIT = 6      # kicks at a locked door before giving up on it
DESCEND_FRAC = 0.7  # go down only at this fraction of max HP
REST_FRAC = 0.6     # rest below this fraction when nothing is near

# Monster glyphs: letters, plus @ & ; ' : (lizards and newts are ':').
MONSTER_CHARS = set("@&;':") | set(
    "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ")
WALK = set(".#<>_{+%!?/=\"()[*$0:;,&")
DIRS: dict[tuple[int, int], str] = {
    (-1, 0): "h", (1, 0): "l", (0, -1): "k", (0, 1): "j",
    (-1, -1): "y", (1, -1): "u", (-1, 1): "b", (1, 1): "n",
}


class Memory:
    def __init__(self) -> None:
        self.last_pray: int = -10000
        self.bad: set[tuple[int, int]] = set()
        self.peaceful: set[tuple[int, int]] = set()
        self.visited: set[tuple[int, int, int]] = set()
        self.resets: int = 0
        self.no_food_turn: int = -10000
        self.kill_spot: tuple[int, int] | None = None
        self.kill_turn: int = -10000
        self.kicks: dict[tuple[int, int, int], int] = {}
        self.swings: dict[tuple[int, int], int] = {}
        self.searches: int = 0
        self.mines: set[tuple[int, int, int]] = set()
        self.searched: set[tuple[int, int, int]] = set()
        self.lenient: bool = False
        self.seen_depth: int = 0
        self.eye_throws: int = 0
        self.down_from: tuple[int, int, int] | None = None
        self.attempts: dict[tuple[int, int, int], int] = {}


state = Memory()
MEMFILE = Path(__file__).with_name("memory.json")


def load_memory(turn: int) -> None:
    """Keep prayer and hunger clocks across runs. A lower turn means a new character."""
    if not MEMFILE.exists():
        return
    data = json.loads(MEMFILE.read_text())
    if turn < int(data.get("turn", 0)):
        return
    state.last_pray = int(data.get("last_pray", -10000))
    state.mines = {(int(a), int(b), int(c)) for a, b, c in data.get("mines", [])}
    state.no_food_turn = int(data.get("no_food_turn", -10000))


def save_memory(turn: int) -> None:
    MEMFILE.write_text(json.dumps({
        "turn": turn, "last_pray": state.last_pray,
        "no_food_turn": state.no_food_turn,
        "mines": sorted(state.mines)}))


CREATE_PREFS = [
    "Valkyrie", "human", "female", "lawful",
    "Yes; start game", "No, just start play",
]


def pick_menu(game: Game) -> bool:
    rows = [r for r in game.menu_rows() if r.selectable]
    for pref in CREATE_PREFS:
        for r in rows:
            if pref.lower() in r.text.lower():
                game.select([r])
                print("MENU picked", pref)
                return True
    return False


def handle_prompt(game: Game) -> bool:
    """Answer an open question. Creation menus are answered; others are declined."""
    need = game.need
    if isinstance(need, AckNeed):
        game.ack()
        return True
    if isinstance(need, YnNeed) and need.prompt.startswith("What do you"):
        game.cancel()  # an item prompt we did not mean to open (ESC never quits here)
        return True
    if isinstance(need, YnNeed):
        game.press("n")
        return True
    if isinstance(need, MenuNeed) and pick_menu(game):
        return True
    if isinstance(need, MenuNeed):
        print("MENU no pick:", [r.text for r in game.menu_rows()][:12])
    game.cancel()
    return True


def in_mines(text: str) -> bool:
    """True when the overview's "You are here" line sits under the Mines heading."""
    heading = ""
    for line in text.splitlines():
        if "You are here" in line:
            return "Mines" in heading
        if line and not line.startswith(" "):
            heading = line
    return False


def overview(game: Game) -> bool:
    """Ctrl-O lists the dungeon branches; no game time passes. True in the Mines."""
    game.press("^o")
    text = game.text()
    print("OVERVIEW:", text[:160].replace("\n", " | "))
    handle_prompt(game)
    return in_mines(text)


def pray(game: Game) -> None:
    m = game.mark()
    game.press("#")
    game.type("pray")
    if isinstance(game.need, YnNeed):
        game.press("y")
    settle(game)
    print("PRAY:", game.since(m).text.replace("\n", " | ")[:200])
    state.last_pray = game.obs.stats.time or 0
    save_memory(state.last_pray)


def eat(game: Game) -> bool:
    """Eat from inventory. False when there was nothing to eat."""
    game.press("e")
    need = game.need
    if isinstance(need, YnNeed):
        if need.choices is not None and "y" in need.choices:
            game.press("y")  # "There is a tin here; eat it?" -- floor food
        else:
            letters = need.letters or ""
            pick = "d" if "d" in letters else (letters[:1] or "n")
            game.press(pick)
    settle(game)
    out = game.last
    text = " ".join(m.text for m in out.messages) if out is not None else ""
    print("EAT:", text[:120])
    if "anything to eat" in text:
        state.no_food_turn = game.obs.stats.time or 0
        save_memory(state.no_food_turn)
        return False
    return True


def nearest_food(game: Game) -> tuple[int, int] | None:
    """Only a corpse we killed in the last 30 turns: old corpses are tainted."""
    spot = state.kill_spot
    turn = game.obs.stats.time or 0
    if spot is None or turn - state.kill_turn > 30:
        return None
    if game.obs.cell(spot[0], spot[1]).char != "%" or spot in state.bad:
        return None
    return spot


def walkable(game: Game, x: int, y: int, ch: str) -> bool:
    if ch in WALK or ch.isalpha() or ch == "@":
        return True
    # An open door is drawn as a wall character in brown.
    if ch not in "|-":
        return False
    return state.lenient or game.obs.cell(x, y).color == "brown"


def hostile_adjacent(game: Game) -> tuple[int, int] | None:
    obs = game.obs
    hx, hy = obs.hero or (-1, -1)
    rows = obs.rows()
    for (dx, dy) in DIRS:
        x, y = hx + dx, hy + dy
        if not (0 <= y < len(rows) and 0 <= x < 80):
            continue
        ch = rows[y][x]
        if ch not in MONSTER_CHARS or ch == "e":  # never melee an 'e' (floating eye)
            continue
        f = obs.fact(x, y)
        if f & (Fact.PET | Fact.STATUE | Fact.HERO):
            continue
        if (x, y) in state.peaceful:
            continue
        return (dx, dy)
    return None


def attack(game: Game, d: tuple[int, int]) -> None:
    obs = game.obs
    hx, hy = obs.hero or (0, 0)
    x, y = hx + d[0], hy + d[1]
    game.press(DIRS[d])
    if isinstance(game.need, YnNeed):
        game.press("n")  # "Really attack?" means peaceful: leave it alone
        state.peaceful.add((x, y))
    out = game.last
    if out is not None and any(
            " kill" in m.text or "destroy" in m.text for m in out.messages):
        state.kill_spot = (x, y)
        state.kill_turn = game.obs.stats.time or 0
    if out is not None and any(
            "owe" in m.text or "peaceful" in m.text.lower() for m in out.messages):
        state.peaceful.add((x, y))  # shopkeeper or other peaceful: not a foe
    # Swinging at the same square many times without a kill: leave it alone.
    n = state.swings.get((x, y), 0) + 1
    state.swings[(x, y)] = n
    if n >= 8:
        state.peaceful.add((x, y))
        print("GIVE UP on", (x, y), "after", n, "swings")


def open_door_adjacent(game: Game) -> bool:
    """Open a closed door next to us; kick it when it is locked."""
    obs = game.obs
    hx, hy = obs.hero or (-1, -1)
    depth = obs.stats.depth or 0
    rows = obs.rows()
    for (dx, dy), key in DIRS.items():
        x, y = hx + dx, hy + dy
        if not (0 <= y < len(rows) and 0 <= x < 80) or rows[y][x] != "+":
            continue
        tries = state.kicks.get((depth, x, y), 0)
        if tries >= KICK_LIMIT:
            continue
        game.press("o")
        game.press(key)
        settle(game)
        out = game.last
        text = " ".join(m.text for m in out.messages) if out is not None else ""
        if "locked" in text:
            game.press("^D")
            game.press(key)
            settle(game)
            state.kicks[(depth, x, y)] = tries + 1
            out = game.last
            text = " ".join(m.text for m in out.messages) if out is not None else ""
            print("KICK:", x, y, tries + 1, text[:100])
        else:
            print("DOOR:", x, y, text[:100])
            if "no door" in text or "nothing" in text or not text:
                # a '+' that is an item (spellbook) or a door we cannot open
                state.kicks[(depth, x, y)] = KICK_LIMIT
        return True
    return False


def frontier(game: Game) -> tuple[int, int] | None:
    """Nearest walkable known square next to an unknown square (BFS)."""
    obs = game.obs
    rows = obs.rows()
    start = obs.hero
    if start is None:
        return None
    seen = {start}
    q: deque[tuple[int, int]] = deque([start])
    bad: set[tuple[int, int]] = state.bad
    depth = obs.stats.depth or 0
    while q:
        x, y = q.popleft()
        if (x, y) != start and (x, y) not in bad and (depth, x, y) not in state.visited:
            for dx, dy in DIRS:
                nx, ny = x + dx, y + dy
                if 0 <= ny < len(rows) and 0 <= nx < 80 and rows[ny][nx] == " ":
                    return (x, y)
        for dx, dy in DIRS:
            nx, ny = x + dx, y + dy
            if not (0 <= ny < len(rows) and 0 <= nx < 80):
                continue
            if (nx, ny) in seen:
                continue
            ch = rows[ny][nx]
            if ch == "+" and state.kicks.get((depth, nx, ny), 0) >= KICK_LIMIT:
                continue
            if walkable(game, nx, ny, ch) or (nx, ny) == start:
                seen.add((nx, ny))
                q.append((nx, ny))
    return None


def dead_end(game: Game) -> tuple[int, int] | None:
    """Nearest reachable corridor square with one walkable neighbour, not yet searched."""
    obs = game.obs
    rows = obs.rows()
    start = obs.hero
    if start is None:
        return None
    depth = obs.stats.depth or 0
    seen = {start}
    q: deque[tuple[int, int]] = deque([start])
    wall_spot: list[tuple[int, int]] = []
    while q:
        x, y = q.popleft()
        n_walk = 0
        for dx, dy in DIRS:
            nx, ny = x + dx, y + dy
            if 0 <= ny < len(rows) and 0 <= nx < 80 and walkable(game, nx, ny, rows[ny][nx]):
                n_walk += 1
        if (x, y) != start and n_walk == 1 and rows[y][x] == "#" \
                and (depth, x, y) not in state.searched:
            return (x, y)
        # Room walls: a floor square beside a wall that a hidden door may sit in.
        if (x, y) != start and rows[y][x] == "." and (depth, x, y) not in state.searched:
            walls = sum(1 for dx, dy in DIRS
                        if 0 <= y + dy < len(rows) and 0 <= x + dx < 80
                        and rows[y + dy][x + dx] in "|-")
            if walls >= 2:
                wall_spot.append((x, y))
        for dx, dy in DIRS:
            nx, ny = x + dx, y + dy
            if not (0 <= ny < len(rows) and 0 <= nx < 80) or (nx, ny) in seen:
                continue
            if walkable(game, nx, ny, rows[ny][nx]):
                seen.add((nx, ny))
                q.append((nx, ny))
    return wall_spot[0] if wall_spot else None


def main(game: Game) -> None:
    settle(game)
    load_memory(game.obs.stats.time or 0)
    if game.at_command:
        game.press("i")
        print("INVENTORY:", game.text()[:700].replace("\n", " | "))
        game.cancel()
    for it in range(ITERS):
        try:
            for _ in range(25):
                r = settle(game)
                if r.ok:
                    break
                handle_prompt(game)
            if game.closed:
                print("episode closed")
                return
            st = game.obs.stats
            hp, hpmax = st.hp or 0, st.hp_max or 1
            turn = st.time or 0
            depth = st.depth or 0

            if (hp <= max(5, hpmax // 7)
                    and turn - state.last_pray > 1000
                    and turn > 150):
                pray(game)
                continue
            foe = hostile_adjacent(game)
            if foe is not None:
                attack(game, foe)
                out = game.last
                said = " / ".join(m.text for m in out.messages)[:90] if out else ""
                print(f"[{it}] D{depth} T{turn} HP{hp}/{hpmax} hit {DIRS[foe]} {said}")
                continue

            if st.hunger in ("Hungry", "Weak", "Fainting"):
                # Weak is major trouble: a prayer 600+ turns after the last one
                # is usually heard (prayer timeout is about rnz(350)).
                if st.hunger in ("Weak", "Fainting") and turn > 150 and \
                        turn - state.last_pray > 600:
                    pray(game)
                    continue
                if hostile_adjacent(game) is not None:
                    pass  # fight first: eating is interrupted by attacks
                elif turn - state.no_food_turn > 200 and eat(game):
                    continue
                food = nearest_food(game)
                if food is not None:
                    r = travel(game, food[0], food[1])
                    if r.ok and game.obs.hero == food:
                        eat(game)
                        continue
                    state.bad.add(food)
                    print(f"[{it}] D{depth} T{turn} food at {food}: {r.reason}")
                    continue

            eye = next((d for d in DIRS if game.obs.cell(
                (game.obs.hero or (0, 0))[0] + d[0],
                (game.obs.hero or (0, 0))[1] + d[1]).char == "e"), None)
            if eye is not None and state.eye_throws < 0:
                # Never melee a floating eye: throw the dagger at it instead.
                state.eye_throws += 1
                game.press("t")
                if isinstance(game.need, YnNeed):
                    game.press("b")
                if game.need is not None and not game.at_command:
                    game.press(DIRS[eye]) if isinstance(game.need, YnNeed) else None
                settle(game)
                out = game.last
                said = " / ".join(m.text for m in out.messages)[:100] if out else ""
                print(f"[{it}] D{depth} THROW dagger at floating eye {DIRS[eye]} {said}")
                continue

            if hp < hpmax * REST_FRAC:
                game.count("s", 20)
                print(f"[{it}] D{depth} T{turn} HP{hp}/{hpmax} rest")
                continue

            if game.obs.hero is not None:
                hx, hy = game.obs.hero
                state.visited.add((depth, hx, hy))
            if open_door_adjacent(game):
                continue

            stairs = [xy for xy in game.obs.find(">")
                      if (depth, xy[0], xy[1]) not in state.mines]
            if depth != state.seen_depth:
                state.seen_depth = depth
                if overview(game):
                    print(f"[{it}] D{depth} already in the Mines (not going back)")
            xl = st.xl or 1
            if stairs and hp >= hpmax * DESCEND_FRAC and xl + 1 >= depth:
                r = travel_to(game, ">")
                if r.ok:
                    desc = here(game).text
                    if "mines" in desc.lower():
                        hx, hy = game.obs.hero or (0, 0)
                        state.mines.add((depth, hx, hy))
                        print(f"[{it}] D{depth} T{turn} this > is the Mines: {desc[:60]}")
                        continue
                    hx, hy = game.obs.hero or (0, 0)
                    state.down_from = (depth, hx, hy)
                    game.press(">")
                    new_depth = game.obs.stats.depth or depth
                    print(f"[{it}] D{depth} T{turn} descend -> {new_depth} (stair says: {desc[:70]})")
                    if new_depth != depth:
                        # Check the branch now, while still on the arrival '<'.
                        state.seen_depth = new_depth
                        if overview(game):
                            print(f"[{it}] MINES entered from D{depth}: going back up")
                            state.mines.add((depth, hx, hy))
                            save_memory(turn)
                            game.press("<")
                else:
                    print(f"[{it}] travel to > failed: {r.reason}")
                    state.bad.add(stairs[0])
                continue

            tgt = frontier(game)
            if tgt is None and not state.lenient:
                # Last resort before searching: let the path cross any wall
                # glyph (travel refuses real walls, and those targets go bad).
                state.lenient = True
                print(f"[{it}] D{depth} T{turn} no frontier: trying wall glyphs")
                continue
            if tgt is None and state.resets < 3:
                state.resets += 1
                state.visited = set()
                state.bad = set()
                print(f"[{it}] D{depth} T{turn} no frontier: resetting memory")
                continue
            if tgt is None:
                if stairs:
                    r = travel_to(game, ">")
                    if r.ok:
                        game.press(">")
                        continue
                if state.searches < 16:
                    state.searches += 1
                    spot = dead_end(game)
                    if spot is not None:
                        for ddx in (-1, 0, 1):
                            for ddy in (-1, 0, 1):
                                state.searched.add((depth, spot[0] + ddx, spot[1] + ddy))
                        travel(game, spot[0], spot[1])
                    game.count("s", 15)
                    state.visited = set()
                    state.bad = set()
                    print(f"[{it}] D{depth} T{turn} dead end: search 15 ({state.searches})")
                    continue
                print(f"[{it}] D{depth} T{turn} stuck: no frontier and no stairs")
                return
            before = game.obs.hero
            r = travel(game, tgt[0], tgt[1])
            key = (depth, tgt[0], tgt[1])
            state.attempts[key] = state.attempts.get(key, 0) + 1
            if (r.reason in ("no_progress", "not_at_command")
                    or (r.reason == "stopped" and game.obs.hero == before)
                    or state.attempts[key] >= 8):
                state.bad.add(tgt)
            print(f"[{it}] D{depth} T{turn} HP{hp}/{hpmax} explore {tgt} {r.reason}")
        except GameOver as e:
            print("GAME OVER:", e)
            return
    st = game.obs.stats
    print(f"END depth={st.depth} hp={st.hp}/{st.hp_max} T={st.time} hunger={st.hunger}")
    print("LAST:", [m.text for m in game.log.last(4)])
