"""b3hk3: explore each level fully, fight what is adjacent, eat, pray when low, then descend.

Run with: nhsdk run b3hk3 bots/b3hk3/explore.py
"""

from collections import deque

from nhsdk import AckNeed, Fact, Game, GameOver, LineNeed, MenuNeed, Outcome, YnNeed, settle, travel, travel_to

MAX_STEPS = 1500
WALK = ".<>{_#$)[%?!*(\"=/,"
DIRS: dict[tuple[int, int], str] = {
    (-1, 0): "h", (0, 1): "j", (0, -1): "k", (1, 0): "l",
    (-1, -1): "y", (1, -1): "u", (-1, 1): "b", (1, 1): "n",
}


def lastout(game: Game) -> Outcome:
    out = game.last
    assert out is not None
    return out


def rows_char(game: Game, x: int, y: int) -> str:
    return game.obs.rows()[y][x]


def in_map(x: int, y: int) -> bool:
    return 0 <= x < 80 and 0 <= y < 21


def is_frontier(rows: list[str], x: int, y: int) -> bool:
    for dx, dy in DIRS:
        nx, ny = x + dx, y + dy
        if in_map(nx, ny) and rows[ny][nx] == " ":
            return True
    return False


def adjacent_hostiles(game: Game, peaceful: set[tuple[int, int]]) -> list[tuple[int, int]]:
    obs = game.obs
    hero = obs.hero
    if hero is None:
        return []
    rows = obs.rows()
    out: list[tuple[int, int]] = []
    for dx, dy in DIRS:
        x, y = hero[0] + dx, hero[1] + dy
        if not in_map(x, y):
            continue
        ch = rows[y][x]
        f = obs.fact(x, y)
        if f & (Fact.PET | Fact.STATUE | Fact.HERO):
            continue
        if ch == "e":
            continue  # floating eye: meleeing it paralyses the hero (lesson from seed 106)
        if (ch.isalpha() or ch in "@&;:'") and (x, y) not in peaceful:
            out.append((x, y))
    return out


def find_goal(game: Game, visited: set[tuple[int, int]]) -> tuple[int, int] | None:
    """Nearest unvisited frontier cell by straight distance; the game's travel finds the path."""
    obs = game.obs
    hero = obs.hero
    if hero is None:
        return None
    rows = obs.rows()
    best: tuple[int, int] | None = None
    best_d = 10**6
    for y in range(21):
        for x in range(80):
            ch = rows[y][x]
            if (x, y) == hero or (x, y) in visited:
                continue
            is_door = ch in "|-" and "brown" in str(obs.cell(x, y).color).lower()  # open door
            if not (ch in WALK or ch == "+" or is_door) or obs.fact(x, y) & Fact.STATUE:
                continue
            if not is_frontier(rows, x, y):
                continue
            d = max(abs(x - hero[0]), abs(y - hero[1]))
            if d < best_d:
                best, best_d = (x, y), d
    return best


STATE = "/home/user/nh-sdk/bots/b3hk3/prayer_turn.txt"


def load_pray() -> int:
    try:
        with open(STATE) as f:
            return int(f.read().strip())
    except (OSError, ValueError):
        return -10000


def save_pray(turn: int) -> None:
    with open(STATE, "w") as f:
        f.write(str(turn))


def dead_end(game: Game, searched: set[tuple[int, int]]) -> tuple[int, int] | None:
    """Nearest corridor dead end not yet searched: hidden passages are found there."""
    obs = game.obs
    hero = obs.hero
    if hero is None:
        return None
    rows = obs.rows()
    best: tuple[int, int] | None = None
    best_d = 10**6
    for y in range(1, 20):
        for x in range(1, 79):
            if rows[y][x] != "#" or (x, y) in searched:
                continue
            n = sum(1 for dx, dy in DIRS if rows[y + dy][x + dx] in WALK or rows[y + dy][x + dx] == "+")
            if n != 1:
                continue
            d = max(abs(x - hero[0]), abs(y - hero[1]))
            if d < best_d:
                best, best_d = (x, y), d
    return best


def push_boulder(game: Game, target: tuple[int, int]) -> None:
    """Travel found no path: push an adjacent boulder (drawn `) toward the target."""
    obs = game.obs
    hero = obs.hero
    if hero is None:
        return
    rows = obs.rows()
    best: tuple[int, int] | None = None
    best_d = 10**6
    for dx, dy in DIRS:
        x, y = hero[0] + dx, hero[1] + dy
        if in_map(x, y) and rows[y][x] in "`0":
            d = max(abs(x - target[0]), abs(y - target[1]))
            if d < best_d:
                best, best_d = (dx, dy), d
    if best is not None:
        game.press(DIRS[best])


def bfs_step(game: Game, target: tuple[int, int]) -> bool:
    """One step along a straight-line-free path over known squares; False if none."""
    obs = game.obs
    start = obs.hero
    if start is None:
        return False
    rows = obs.rows()
    prev: dict[tuple[int, int], tuple[int, int] | None] = {start: None}
    q: deque[tuple[int, int]] = deque([start])
    while q:
        cur = q.popleft()
        if cur == target:
            break
        for dx, dy in DIRS:
            nx, ny = cur[0] + dx, cur[1] + dy
            if not in_map(nx, ny) or (nx, ny) in prev:
                continue
            ch = rows[ny][nx]
            is_door = ch in "|-+" and "brown" in str(obs.cell(nx, ny).color).lower()
            if (ch in WALK or ch == "+" or is_door or (nx, ny) == target) and not obs.fact(nx, ny) & Fact.STATUE:
                prev[(nx, ny)] = cur
                q.append((nx, ny))
    if target not in prev:
        return False
    cur = target
    while prev[cur] is not None and prev[cur] != start:
        cur = prev[cur]  # type: ignore[assignment]
    game.press(DIRS[(cur[0] - start[0], cur[1] - start[1])])
    return True


FOOD_WORDS = ("food ration", "lembas", "cram", "tripe", "egg", "apple", "carrot", "orange",
              "pancake", "fortune cookie", "meatball", "candy", "banana", "melon", "kelp", "slime mold")


def pick_food(game: Game) -> bool:
    """Walk to the nearest food item (not a corpse) on the map and pick it up."""
    obs = game.obs
    hero = obs.hero
    items = [c for c in obs.find("%") if c != hero]
    if hero is None or not items:
        return False
    target = min(items, key=lambda c: max(abs(c[0] - hero[0]), abs(c[1] - hero[1])))
    if target != hero:
        travel(game, target[0], target[1])
        return True  # acted; the next iteration sees whether we are there
    m = game.mark()
    game.press(",")
    need = game.need
    if isinstance(need, MenuNeed):
        rows = [r for r in game.menu_rows() if r.selectable and any(w in r.text.lower() for w in FOOD_WORDS)
                and "corpse" not in r.text.lower()]
        if rows:
            game.select([rows[0]])
        else:
            game.select([])
    settle(game)
    print("pickup:", game.since(m).text.replace("\n", " | ")[:160])
    return True


def engrave_elbereth(game: Game) -> bool:
    """E - Elbereth in the dust. Most monsters will not melee a hero standing on it."""
    game.press("E")
    for _ in range(6):
        need = game.need
        if isinstance(need, YnNeed):
            if "add to" in need.prompt or "erase" in need.prompt.lower():
                game.press("n")
            elif "write with" in need.prompt:
                game.press("-")
            else:
                game.cancel()
                return False
        elif isinstance(need, LineNeed):
            game.type("Elbereth")
            settle(game)
            return True
        elif isinstance(need, AckNeed):
            game.ack()
        else:
            game.cancel()
            return False
    settle(game)
    return False


def nearest_monster(game: Game) -> tuple[int, int] | None:
    """Nearest visible monster letter on the map that is not the pet, a statue or a floating eye."""
    obs = game.obs
    hero = obs.hero
    if hero is None:
        return None
    rows = obs.rows()
    best: tuple[int, int] | None = None
    best_d = 10**6
    for y in range(21):
        for x in range(80):
            ch = rows[y][x]
            if (x, y) == hero or not (ch.isalpha() or ch == "@"):
                continue
            if ch == "e" or obs.fact(x, y) & (Fact.PET | Fact.STATUE):
                continue
            d = max(abs(x - hero[0]), abs(y - hero[1]))
            if d < best_d:
                best, best_d = (x, y), d
    return best


def adjacent_any(game: Game) -> bool:
    """Any monster next to the hero, peaceful or not, excluding the pet."""
    obs = game.obs
    hero = obs.hero
    if hero is None:
        return False
    rows = obs.rows()
    for dx, dy in DIRS:
        x, y = hero[0] + dx, hero[1] + dy
        if in_map(x, y) and (rows[y][x].isalpha() or rows[y][x] == "@") and not obs.fact(x, y) & (Fact.PET | Fact.STATUE):
            return True
    return False


def pray(game: Game) -> str:
    m = game.mark()
    game.press("#")
    if not isinstance(game.need, LineNeed):
        game.cancel()  # never type letters that would run as commands (p = pay, r = read ...)
        return "no extended command prompt"
    game.type("pray")
    if isinstance(game.need, YnNeed):
        game.press("y")
    settle(game)
    save_pray(game.obs.stats.time or 0)
    return game.since(m).text


def eat(game: Game, corpse_only: bool = False) -> bool:
    game.press("e")
    need = game.need
    if isinstance(need, YnNeed):
        if "corpse" in need.prompt:
            game.press("y")
        elif corpse_only:
            game.cancel()
            return False
        elif need.letters:
            game.select(need.letters[0])
        else:
            game.cancel()
            return False
    else:
        game.cancel()
        return False
    settle(game)
    msgs = lastout(game).text
    print("eat:", msgs.replace("\n", " | ")[:120])
    return True


def chargen(game: Game) -> None:
    """Character creation: human lawful female Valkyrie, "No, just start play"."""
    for _ in range(30):
        if game.at_command:
            return
        need = game.need
        if isinstance(need, YnNeed):
            if "pick character" in need.prompt:
                game.press("n")
                continue
            print("yn prompt during chargen:", need.prompt)
            return
        if isinstance(need, AckNeed):
            game.ack()
            continue
        if isinstance(need, MenuNeed):
            rows = [r.text.lower() for r in game.menu_rows()]
            text = (need.menu + " " + need.content).lower()
            if "no, just start play" in rows:
                game.select("no, just start play")
            elif "yes; start game" in rows:
                game.select("yes; start game")
            elif "a valkyrie" in rows:
                game.select("a valkyrie")
            elif "human" in rows:
                game.select("human")
            elif "female" in rows:
                game.select("female")
            elif "lawful" in rows:
                game.select("lawful")
            elif "tutorial" in text:
                game.select("no, just start play")
            else:
                print("unknown chargen menu:", text[:200], rows)
                return
            continue
        print("unexpected chargen need:", need)
        return


def main(game: Game) -> None:
    if not game.at_command:
        chargen(game)
        settle(game)
        save_pray(-10000)  # a new character has no prayer timer yet
    visited: set[tuple[int, int]] = set()
    tries: dict[tuple[int, int], int] = {}
    peaceful: set[tuple[int, int]] = set()
    depth = game.obs.stats.depth or 1
    print("start Dlvl", depth, "turn", game.obs.stats.time)
    last_pray = load_pray()
    no_food_until = -1
    corpses: list[tuple[int, int, int]] = []
    stall = 0
    last_pos: tuple[tuple[int, int] | None, int] = (None, -1)
    goal_hint: tuple[int, int] | None = None
    searches = 0
    second_pass = False
    stuck_cycles = 0
    down_fails = 0
    dive_fails = 0
    elbereth_turn = -100
    peaceful_turn = -1
    prev_hp = 10**6
    searched: set[tuple[int, int]] = set()
    dead_target: tuple[int, int] | None = None
    dead_tries = 0
    dead_searches = 0
    trace: list[str] = []
    try:
        for step in range(MAX_STEPS):
            if not game.at_command:
                r = settle(game)
                if not r.ok:
                    print("question open, cancelling:", r.reason, r.need)
                    game.cancel()
                    if isinstance(r.need, YnNeed) and "Step into" in r.need.prompt:
                        game.count("s", 5)  # a cloud drifts off in a few turns
                    continue
            st = game.obs.stats
            hp, hpmax = st.hp or 0, st.hp_max or 1
            turn = st.time or 0
            if last_pray > turn:
                last_pray = -10000  # a new character: the old prayer timer is gone
            if st.depth and st.depth != depth:
                depth = st.depth
                print("NEW LEVEL Dlvl", depth, "turn", turn, "xl", st.xl, "hp", hp, "/", hpmax)
                visited.clear()
                tries.clear()
                peaceful.clear()
                searches = 0
                second_pass = False
                dive_fails = 0
                searched.clear()
            hunger = str(st.hunger).upper() if st.hunger is not None else ""
            weak = "WEAK" in hunger or "FAINT" in hunger
            if step % 50 == 0 and hunger:
                print("status step", step, "turn", turn, "hunger", hunger, "hp", hp)
            engulf_text = " ".join(m.text for m in game.log.last(4))
            if "engulfs you" in engulf_text or "barely breathe" in engulf_text or "What are you looking for" in engulf_text:
                # swallowed: every direction hits the engulfer, so attack it
                print("engulfed at hp", hp, "; attacking")
                game.press("l")
                continue
            if turn != peaceful_turn:
                peaceful.clear()  # peaceful cells are remembered for one turn only: monsters move
                peaceful_turn = turn
            foes = adjacent_hostiles(game, peaceful)
            if ("WEAK" in hunger or "FAINT" in hunger) and turn > 100 and turn - last_pray > (700 if "FAINT" in hunger else 1000):
                # checked before the fight branch: a monster that will not die must not starve the hero
                print("praying for hunger (before fighting) at turn", turn, ":", pray(game))
                last_pray = turn
                continue
            if adjacent_any(game) and hp <= max(5, hpmax // 7) and turn > 100 and turn - last_pray > 600:
                print("low hp", hp, "/", hpmax, "praying at turn", turn, ":", pray(game))
                last_pray = turn
                continue
            if not foes and hp < prev_hp and hp < 0.5 * hpmax:
                # something hurts us from range: go and fight it instead of standing still
                target_m = nearest_monster(game)
                if target_m is not None:
                    elbereth_turn = turn + 300  # no more Elbereth for a while
                    print("hit from range at hp", hp, "; hunting the", game.obs.rows()[target_m[1]][target_m[0]], "at", target_m)
                    travel(game, target_m[0], target_m[1])
                    prev_hp = hp
                    continue
            prev_hp = hp
            if False and foes and hp < 0.35 * hpmax:  # disabled: engraving costs a turn the foe uses
                if turn - elbereth_turn > 15:
                    elbereth_turn = turn
                    print("low hp", hp, "/", hpmax, "engraving Elbereth at turn", turn, ":", engrave_elbereth(game))
                else:
                    game.keys("ms")  # search even with a monster adjacent (plain s is refused then)
                continue
            if foes:
                hero = game.obs.hero
                assert hero is not None
                fx, fy = foes[0]
                game.press(DIRS[(fx - hero[0], fy - hero[1])])
                if "You kill" in lastout(game).text or "You destroy" in lastout(game).text:
                    corpses.append((fx, fy, turn))
                if isinstance(game.need, YnNeed) and "Really attack" in game.need.prompt:
                    game.press("n")
                    peaceful.add((fx, fy))
                    print("peaceful at", (fx, fy), "left alone")
                continue
            while corpses and turn - corpses[-1][2] > 40:
                corpses.pop()
            if corpses and "SATIATED" not in hunger:  # fresh kills are food; old ones are not eaten
                cx, cy, _ = corpses[-1]
                hero_now = game.obs.hero
                if hero_now == (cx, cy):
                    corpses.pop()
                    if eat(game, corpse_only=True):
                        print("ate a fresh corpse at turn", turn)
                    continue
                if hero_now is not None and max(abs(cx - hero_now[0]), abs(cy - hero_now[1])) <= 8:
                    if travel(game, cx, cy).reason == "no_progress":
                        corpses.pop()
                    continue
                corpses.pop()
            recent = " ".join(m.text for m in game.log.last(8))
            if ("deathly sick" in recent or "sickness" in recent) and turn - last_pray > 600:
                print("sick, praying at turn", turn, ":", pray(game))
                last_pray = turn
                continue
            fainting = "FAINT" in hunger
            if weak and (turn - last_pray > 1000 or (fainting and turn - last_pray > 300)) and turn > 100:
                print("praying for hunger at turn", turn, ":", pray(game))
                last_pray = turn
                continue
            if ("HUNGRY" in hunger or weak) and turn > no_food_until:
                if eat(game):
                    print("ate at turn", turn)
                    continue
                while corpses and turn - corpses[-1][2] > 40:
                    corpses.pop()  # older corpses can be tainted: food poisoning kills
                if corpses:
                    cx, cy, _ = corpses.pop()
                    if game.obs.hero != (cx, cy):
                        travel(game, cx, cy)
                        continue
                if pick_food(game):
                    continue
                no_food_until = turn + 150
            pos_now = (game.obs.hero, turn)
            stall = stall + 1 if pos_now == last_pos else 0
            last_pos = pos_now
            if stall >= 20:
                print("stalled at", game.obs.hero, "turn", turn, "; searching and giving up on nearby goals")
                trace.append("stall at %s" % (game.obs.hero,))
                game.count("s", 3)
                stall = 0
                if goal_hint is not None:
                    visited.add(goal_hint)
                continue
            if hp < 0.4 * hpmax and not ("HUNGRY" in hunger or weak):
                game.count("s", 20)  # rest: costs game turns, not runs
                continue
            if game.obs.find(">") and (st.xl or 1) >= depth and dive_fails < 40:
                # dive rule: experience level at least the dungeon level, then take the stairs
                r = travel_to(game, ">")
                if r.ok:
                    game.press(">")
                    print("descended at turn", turn, "xl", st.xl, "from Dlvl", depth)
                    continue
                dive_fails += 1
                if dive_fails in (5, 15):
                    # the game's route to the stairs runs through a boulder (each push stops travel):
                    # first walk to a room cell so the route from there avoids the corridor
                    print("dive travel keeps stopping (", r.reason, "); waypoint at (30, 3)")
                    travel(game, 30, 3)
                    continue
                downs = game.obs.find(">")
                if r.reason == "no_progress" and downs:
                    push_boulder(game, downs[0])
                continue
            goal = find_goal(game, visited)
            goal_hint = goal
            if goal is not None:
                hero = game.obs.hero
                assert hero is not None
                gx, gy = goal
                ch = game.obs.rows()[gy][gx]
                dist = max(abs(gx - hero[0]), abs(gy - hero[1]))
                orth = gx == hero[0] or gy == hero[1]
                if dist == 1 and (ch != "+" or orth):
                    game.press(DIRS[(gx - hero[0], gy - hero[1])])
                    if ch == "+" and "locked" in lastout(game).text.lower():
                        game.press("^D")
                        game.press(DIRS[(gx - hero[0], gy - hero[1])])
                    trace.append("step %s -> %s moved=%s" % (hero, goal, lastout(game).moved))
                    if not lastout(game).moved:
                        tries[goal] = tries.get(goal, 0) + 1
                    if tries.get(goal, 0) >= 3 or game.obs.hero == goal:
                        visited.add(goal)
                else:
                    target = goal
                    if ch == "+":
                        # travel cannot enter a closed door: stand beside it
                        opts = [(gx + ddx, gy + ddy) for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                                if in_map(gx + ddx, gy + ddy) and rows_char(game, gx + ddx, gy + ddy) in WALK]
                        if opts:
                            target = min(opts, key=lambda c: max(abs(c[0] - hero[0]), abs(c[1] - hero[1])))
                    r = travel(game, target[0], target[1])
                    trace.append("travel %s -> %s (%s)" % (goal, target, r.reason))
                    tries[goal] = tries.get(goal, 0) + 1
                    if r.reason == "no_progress" or game.obs.hero == goal:
                        visited.add(goal)
                        push_boulder(game, target)
                if tries.get(goal, 0) >= 6:
                    visited.add(goal)
                continue
            # Nothing left to explore on this level.
            if not second_pass and visited:
                # the first pass may have given up on goals that were only blocked for a moment
                print("second pass over", len(visited), "given-up cells on Dlvl", depth)
                visited.clear()
                tries.clear()
                second_pass = True
                continue
            r = travel_to(game, ">")  # also finds the stairs under the hero
            if r.ok:
                game.press(">")
                print("descend attempt at turn", turn, "messages:", lastout(game).text)
                continue
            if r.reason != "not_found":
                down_fails += 1
                if down_fails <= 3:
                    print("travel to > :", r.reason, lastout(game).text[-200:])
                down_target = None
                for y in range(21):
                    for x in range(80):
                        if game.obs.rows()[y][x] == ">":
                            down_target = (x, y)
                if down_target is not None and down_fails < 200 and bfs_step(game, down_target):
                    continue
                continue
            if dead_target is None:
                dead_target = dead_end(game, searched)
                dead_tries = 0
                dead_searches = 0
            if dead_target is not None:
                if game.obs.hero != dead_target and dead_tries < 6:
                    dead_tries += 1
                    r = travel(game, dead_target[0], dead_target[1])
                    trace.append("to dead end %s (%s)" % (dead_target, r.reason))
                    continue
                if game.obs.hero == dead_target and dead_searches < 3:
                    dead_searches += 1
                    print("searching at dead end", dead_target, "Dlvl", depth)
                    game.count("s", 10)
                    continue
                searched.add(dead_target)
                dead_target = None
                continue
            if searches < 15:
                game.count("s", 10)
                searches += 1
                if searches % 5 == 0:
                    visited.clear()  # look again: searching may have shown new squares
                continue
            stuck_cycles += 1
            print("no down stairs found yet, Dlvl", depth, "cycle", stuck_cycles)
            if stuck_cycles >= 4:
                print("level explored, no down stairs found, Dlvl", depth)
                break
            searches = 0
            visited.clear()
            tries.clear()
            second_pass = False
        else:
            print("step budget used")
    except GameOver:
        print("GAME OVER")
    st = game.obs.stats
    print("END Dlvl", st.depth, "HP", st.hp, "/", st.hp_max, "XL", st.xl, "turn", st.time,
          "hunger", st.hunger)
    for line in game.ending:
        print(line)
    print("trace tail:")
    print("\n".join(trace[-25:]))
    print("\n".join(m.text for m in game.log.last(25)))
    print(game.screen())
