"""b3hk1: explore the level, fight what is hostile, eat, pray when Weak, descend.

Run: nhsdk run b3hk1 bots/b3hk1/dive.py
"""

from __future__ import annotations

from collections import deque
from pathlib import Path
from typing import Callable

from nhsdk import Fact, Game, MenuNeed, YnNeed, here, look, settle, travel, travel_to

STATE = Path(__file__).with_name("state.txt")
DIRS: dict[tuple[int, int], str] = {
    (-1, -1): "y", (0, -1): "k", (1, -1): "u", (-1, 0): "h",
    (1, 0): "l", (-1, 1): "b", (0, 1): "j", (1, 1): "n",
}
PASSABLE = set(".#+<>_{^\"'!?[)%=/*($")  # floor, corridor, doors, stairs, items
SAFE_CORPSES = ("newt", "jackal", "rat", "gnome", "dwarf", "gecko", "lichen",
                "goblin", "fox", "coyote", "hobbit", "orc", "bat")
SAFE_FOOD = ("food ration", "lembas", "cram", "apple", "carrot", "fortune cookie",
             "pancake")  # tripe: "Yak - dog food!" and vomiting for a human
MAX_STEPS = 1200
visited: set[tuple[int, int]] = set()
bad_food: set[tuple[int, int]] = set()
searched: set[tuple[int, int]] = set()
attempts: dict[tuple[int, int], int] = {}
resting = False
level_depth = [0]
level_arrival = [0]
no_food = False  # set when the pack has nothing to eat; cleared on a new level
killed: dict[tuple[int, int], int] = {}  # square -> turn we killed something there
door_tries: dict[tuple[int, int], int] = {}


def ensure(game: Game) -> bool:
    """Clear --More-- and refuse any question we did not ask for. False if the episode ended."""
    for _ in range(12):
        if game.closed:
            return False
        if game.at_command:
            return True
        r = settle(game)
        if r.ok:
            return True
        need = game.need
        if isinstance(need, YnNeed) and "or ?*" in need.prompt:
            print("  item question:", need.prompt, "-> cancel")
            game.cancel()
        elif isinstance(need, YnNeed):
            print("  question:", need.prompt, "-> n")
            game.press("n")
        else:
            print("  unexpected question:", type(need).__name__, "-> cancel")
            game.cancel()
    return game.at_command


def pray(game: Game) -> None:
    """Pray once. Records the turn; a prayer that is not heard blocks the next one for 1500 turns."""
    t = game.obs.stats.time
    if t is None:
        print("  no turn counter; not praying")
        return
    m = game.mark()
    game.press("#")
    game.type("pray")
    if isinstance(game.need, YnNeed):
        game.press("y")
    settle(game)
    msgs = [x.text for x in game.since(m).messages]
    print("  prayed:", msgs[:4])
    heard = not any("displeased" in x or "durst" in x or "smite" in x for x in msgs)
    STATE.write_text(str(t if heard else t + 1500))


def last_pray() -> int:
    """Turn of the last prayer; the next one is allowed 1000 turns later."""
    try:
        return int(STATE.read_text())
    except (FileNotFoundError, ValueError):
        return -10000


def may_pray(game: Game) -> bool:
    t = game.obs.stats.time
    # the prayer timeout starts at 300 and falls by about 1 a turn: praying earlier fails
    return t is not None and t >= 300 and t - last_pray() > 1500


def eat_here_or_pack(game: Game) -> bool:
    """Eat from the floor if the game offers a safe item, else from the pack. True if food was taken."""
    m = game.mark()
    game.press("e")
    ate = False
    for _ in range(6):
        if game.closed or game.at_command:
            break
        need = game.need
        if isinstance(need, YnNeed):
            p = need.prompt.lower()
            if "eat it" in p and "here" in p:
                if "corpse" in p:
                    ok = any(n in p for n in SAFE_CORPSES) and fresh(game, game.obs.hero or (-1, -1))
                else:
                    ok = any(f in p for f in SAFE_FOOD)
                print("  floor:", need.prompt, "->", "y" if ok else "n")
                game.press("y" if ok else "n")
                if ok:
                    ate = True
            elif "What do you want to eat" in need.prompt:
                if need.letters:
                    game.press(need.letters[0])
                    ate = True
                else:
                    game.cancel()
            elif "Stop eating" in need.prompt or "stop eating" in p:
                game.press("y")
            else:
                print("  eat question:", need.prompt, "-> n")
                game.press("n")
        else:
            game.cancel()
    settle(game)
    msgs = [x.text for x in game.since(m).messages]
    print("  eat:", msgs[:3])
    if any("anything to eat" in t or "that object" in t for t in msgs):
        return False
    return ate


def pick_up_food(game: Game) -> None:
    global no_food
    m = game.mark()
    game.press(",")
    if isinstance(game.need, MenuNeed):
        for row in game.menu_rows():
            if row.selectable and any(f in row.text.lower() for f in SAFE_FOOD):
                game.select([row])
                break
        else:
            game.cancel()
    settle(game)
    print("  pick up:", [x.text for x in game.since(m).messages][:2])
    if any("You have a little trouble" not in x.text and "(" in x.text for x in game.since(m).messages):
        no_food = False
    no_food = False


def hunger_step(game: Game) -> bool:
    """Handle Hungry / Weak. True if it used the turn (so the loop restarts)."""
    h = game.obs.stats.hunger
    if h is None:
        return False
    if h in ("Weak", "Fainting") and may_pray(game):
        pray(game)
        return True
    global no_food
    hero = game.obs.hero
    if hero is not None and hero not in bad_food and not no_food:
        if eat_here_or_pack(game):
            return True
        bad_food.add(hero)
        no_food = True
    if no_food or h is not None:
        # hungry: look for safe food lying on the map, pick it up or eat it here
        spot = nearest(game, lambda x, y: game.obs.cell(x, y).char == "%" and (x, y) not in bad_food)
        if spot is not None:
            r = travel(game, *spot)
            text = here(game).text.lower()
            print("  food on map", spot, r.reason, text[:70])
            if "for sale" in text or "unpaid" in text:
                bad_food.add(spot)
                return True
            if r.ok and "for sale" not in text and "corpse" in text and fresh(game, spot):
                if eat_here_or_pack(game):
                    return True
            if r.ok and "for sale" not in text and any(f in text for f in SAFE_FOOD):
                pick_up_food(game)
                return True
            bad_food.add(spot)
            return True
    food = nearest(game, lambda x, y: fresh(game, (x, y)) and (x, y) not in bad_food)
    if food is not None:
        r = travel(game, *food)
        print("  go to food", food, r.reason)
        if r.ok and game.obs.hero not in bad_food and eat_here_or_pack(game):
            return True
        bad_food.add(food)
        return True
    return False


def fresh(game: Game, sq: tuple[int, int]) -> bool:
    t = killed.get(sq)
    return t is not None and (game.obs.stats.time or 0) - t <= 30


def monsters(game: Game) -> list[tuple[int, int, str]]:
    hero = game.obs.hero
    out: list[tuple[int, int, str]] = []
    if hero is None:
        return out
    for y, row in enumerate(game.obs.cells):
        for x, c in enumerate(row):
            if not c.char.isalpha() and c.char not in "@&':;":
                continue
            if c.char == "e":  # floating eye: melee means paralysis
                continue
            if (x, y) == hero:
                continue
            f = game.obs.fact(x, y)
            if f & (Fact.PET | Fact.HERO | Fact.STATUE):
                continue
            if max(abs(x - hero[0]), abs(y - hero[1])) == 1:
                out.append((x, y, c.char))
    return out


def fight_adjacent(game: Game) -> bool:
    hero = game.obs.hero
    if hero is None:
        return False
    for mx, my, ch in monsters(game):
        text = look(game, mx, my).text
        if "peaceful" in text:
            continue
        key = DIRS.get((mx - hero[0], my - hero[1]))
        if key is None:
            continue
        m = game.mark()
        game.press("F")
        game.press(key)
        msgs = " / ".join(x.text for x in game.since(m).messages)
        print("  attack", ch, "->", msgs[:110])
        if "You kill" in msgs or "You destroy" in msgs:
            killed[(mx, my)] = game.obs.stats.time or 0
        ensure(game)
        return True
    return False


def open_adjacent_door(game: Game) -> bool:
    hero = game.obs.hero
    if hero is None:
        return False
    rows = game.obs.rows()
    for (dx, dy), key in DIRS.items():
        x, y = hero[0] + dx, hero[1] + dy
        if not (0 <= y < 21 and 0 <= x < 80) or rows[y][x] != "+":
            continue
        n = door_tries.get((x, y), 0)
        if n >= 4:
            continue
        door_tries[(x, y)] = n + 1
        m = game.mark()
        game.press("o")
        game.press(key)
        msgs = " / ".join(t.text for t in game.since(m).messages)
        print("  open door", (x, y), "->", msgs[:100])
        if "locked" in msgs:
            m = game.mark()
            game.press("^D")
            game.press(key)
            print("  kick ->", " / ".join(t.text for t in game.since(m).messages)[:100])
        ensure(game)
        return True
    return False


def walkable(game: Game, x: int, y: int) -> bool:
    if not (0 <= y < 21 and 0 <= x < 80):
        return False
    c = game.obs.cell(x, y)
    if c.char in PASSABLE:
        return True
    # an open door is drawn as | or - in brown
    return c.char in "|-" and c.color in ("brown", "yellow")


def nearest(game: Game, want: Callable[[int, int], bool]) -> tuple[int, int] | None:
    hero = game.obs.hero
    if hero is None:
        return None
    seen = {hero}
    q: deque[tuple[int, int]] = deque([hero])
    while q:
        x, y = q.popleft()
        if (x, y) != hero and want(x, y):
            return (x, y)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                nx, ny = x + dx, y + dy
                if (nx, ny) in seen or not (0 <= ny < 21 and 0 <= nx < 80):
                    continue
                if walkable(game, nx, ny):
                    seen.add((nx, ny))
                    q.append((nx, ny))
    return None


def frontier(game: Game) -> tuple[int, int] | None:
    rows = game.obs.rows()
    hero = game.obs.hero
    if hero is not None:
        visited.add(hero)

    def unknown_next(x: int, y: int) -> bool:
        if (x, y) in visited:
            return False
        return any(
            0 <= y + dy < 21 and 0 <= x + dx < 80 and rows[y + dy][x + dx] == " "
            for dx in (-1, 0, 1) for dy in (-1, 0, 1))

    return nearest(game, unknown_next)


def dead_end(game: Game) -> tuple[int, int] | None:
    """Nearest corridor square with one way out that we have not searched yet."""
    def want(x: int, y: int) -> bool:
        if (x, y) in searched or not (0 <= y < 21 and 0 <= x < 80) or game.obs.cell(x, y).char != "#":
            return False
        n = sum(1 for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                if (dx or dy) and walkable(game, x + dx, y + dy))
        return n <= 1
    return nearest(game, want)


def wall_spot(game: Game) -> tuple[int, int] | None:
    """Nearest room floor square beside a wall that no earlier search covered."""
    def want(x: int, y: int) -> bool:
        if not (0 <= y < 21 and 0 <= x < 80) or game.obs.cell(x, y).char != ".":
            return False
        if any(abs(x - sx) <= 1 and abs(y - sy) <= 1 for sx, sy in searched):
            return False
        return any(0 <= y + dy < 21 and 0 <= x + dx < 80
                   and game.obs.cell(x + dx, y + dy).char in "|-"
                   for dx in (-1, 0, 1) for dy in (-1, 0, 1))
    return nearest(game, want)


def main(game: Game) -> None:
    visited.clear()
    bad_food.clear()
    searched.clear()
    attempts.clear()
    steps = 0
    if not STATE.with_suffix(".xinfo").exists() and game.at_command:
        game.press("^X")
        print("  ^X screen:", game.screen()[:900])
        print("  ^X text:", game.text()[:600] if not game.at_command else "")
        game.cancel()
        settle(game)
        STATE.with_suffix(".xinfo").write_text("checked")
    while steps < MAX_STEPS and not game.closed:
        steps += 1
        if not ensure(game):
            break
        st = game.obs.stats
        hp, hpmax = st.hp or 0, st.hp_max or 1
        bad = [c.text for c in game.obs.conditions if c.text in ("FoodPois", "Ill", "Stone", "Slime")]
        if (bad or hp * 7 <= hpmax) and may_pray(game):
            print("  major trouble", bad, hp, hpmax, "-> pray")
            pray(game)
            continue
        if hunger_step(game):
            continue
        if fight_adjacent(game):
            continue
        if open_adjacent_door(game):
            continue
        recent = " ".join(x.text for x in game.log.last(4))
        if "engulfs you" in recent or "laden with moisture" in recent or "You are engulfed" in recent:
            # inside an engulfer: any direction hits it
            m = game.mark()
            game.press("F")
            game.press("h")
            print("  engulfed: attack ->", " / ".join(x.text for x in game.since(m).messages)[:100])
            ensure(game)
            continue
        if hp * 10 < hpmax * 6:
            resting = True
        if hp * 10 >= hpmax * 9:
            resting = False
        if resting:
            print("  low hp", hp, hpmax, "resting")
            game.count("s", 20)
            continue
        depth = st.depth or 1
        turn = st.time or 0
        if depth != level_depth[0]:
            level_depth[0] = depth
            level_arrival[0] = turn
        on_level = turn - level_arrival[0]
        # take known stairs when XL keeps up with the depth, or after 600 turns on a level
        ready = (st.xl or 1) >= depth or on_level > 600
        if ready and hp * 10 >= hpmax * 7:
            r = travel_to(game, ">")
            if r.ok:
                print("  on > at Dlvl", depth, "xl", st.xl, "-> descend")
                game.press(">")
                visited.clear()
                bad_food.clear()
                attempts.clear()
                searched.clear()
                no_food = False
                continue
            if r.reason not in ("not_found", "arrived"):
                print("  to >:", r.reason)
                continue
        target = frontier(game)
        if target is None:
            spot = dead_end(game) or wall_spot(game)
            if spot is not None:
                searched.add(spot)
                r = travel(game, *spot)
                print("  nothing left: search at", spot, r.reason)
                if r.ok:
                    game.count("s", 12)
                continue
            print("  nothing left and nowhere to search; searching here")
            game.count("s", 15)
            visited.clear()
            searched.clear()
            continue
        r = travel(game, *target)
        attempts[target] = attempts.get(target, 0) + 1
        if attempts[target] >= 3:
            visited.add(target)
        if not r.ok and r.reason != "stopped":
            print("  travel", r.reason, target, [x.text for x in r.outcome.messages][:2])
    st = game.obs.stats
    print("END depth", st.depth, "xl", st.xl, "hp", st.hp, "/", st.hp_max, "turn", st.time,
          "hunger", st.hunger, "steps", steps)
    if game.closed:
        print("EPISODE ENDED:", getattr(game, "ending", None))
    else:
        print(game.screen())
