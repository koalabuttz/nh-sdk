"""b3hk4 play loop: explore, fight hostiles, eat, pray when low, descend.

Typed for mypy --strict. Run: nhsdk run b3hk4 bots/b3hk4/play.py
Peaceful monsters are never attacked (farlook says "peaceful").
"""

import json
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path

from nhsdk import Fact, Game, GameOver, Result, YnNeed, here, look, settle, travel, travel_to

STATE_FILE = Path(__file__).with_name("state.json")
DIRS: dict[tuple[int, int], str] = {
    (-1, -1): "y", (0, -1): "k", (1, -1): "u",
    (-1, 0): "h", (1, 0): "l",
    (-1, 1): "b", (0, 1): "j", (1, 1): "n",
}
PRAY_GAP = 1000   # hunger: wait this long after a prayer
SOS_GAP = 350     # low HP: prayer timeout is usually below 200 within ~150-300 turns
DECISION_CAP = 300
LEVEL_STEP_CAP = 400  # decisions spent on one level before heading down anyway
DESCEND_MARGIN = 2   # go down when XL >= Dlvl + this, or the level is explored


@dataclass
class Run:
    level: int = -1
    waits: int = 0
    searches: int = 0
    eat_fail: int = 0
    hidden: int = 0
    stalls: int = 0
    resets: int = 0
    pushes: int = 0
    level_steps: int = 0
    bad_food: set[tuple[int, int]] = field(default_factory=set)
    bad_boulders: set[tuple[int, int]] = field(default_factory=set)
    searched: list[tuple[int, int]] = field(default_factory=list)
    stuck_count: int = 0
    closing: int = 0
    manual_down: int = 0
    prev_hp: int = 999
    trace: int = 0
    label: str = "start"
    kicks: dict[tuple[int, int], int] = field(default_factory=dict)
    visited: set[tuple[int, int]] = field(default_factory=set)


def load_last_pray() -> int:
    try:
        return int(json.loads(STATE_FILE.read_text())["last_pray"])
    except (OSError, ValueError, KeyError):
        return -100000


def save_last_pray(turn: int) -> None:
    STATE_FILE.write_text(json.dumps({"last_pray": turn}))


def pray(game: Game) -> str:
    m = game.mark()
    game.press("#")
    game.type("pray")
    if isinstance(game.need, YnNeed):
        game.press("y")
    settle(game)
    return game.since(m).text


def eat(game: Game) -> str:
    m = game.mark()
    game.press("e")
    need = game.need
    if isinstance(need, YnNeed) and "here" in need.prompt:
        game.press("y")
    elif isinstance(need, YnNeed) and need.letters:
        game.select(need.letters[0])
    else:
        game.cancel()
        return "no food offered"
    settle(game)
    return game.since(m).text


SAFE_FOOD = ("jackal", "newt", "iguana", "gnome", "rat", "gecko", "lichen", "hill orc", "cave spider",
             "dwarf", "food ration", "cram", "fortune cookie", "apple", "carrot")
BAD_FOOD = ("zombie", "mummy", "kobold", "egg", "mold", "cockatrice", "chickatrice",
            "acid", "poison", "lizard", "corpse of a")


def eat_here(game: Game) -> str:
    """Eat the food lying on the hero's square, if its name is on the safe list."""
    m = game.mark()
    game.press("e")
    need = game.need
    if isinstance(need, YnNeed) and "here" in need.prompt:
        name = need.prompt.lower()
        if any(w in name for w in SAFE_FOOD) and not any(w in name for w in BAD_FOOD):
            game.press("y")
        else:
            game.press("n")
            game.cancel()
            return "not safe to eat: " + need.prompt
    else:
        game.cancel()
        return "nothing edible here"
    settle(game)
    return game.since(m).text


def monsters(game: Game, hero: tuple[int, int]) -> list[tuple[int, int, str]]:
    out: list[tuple[int, int, str]] = []
    rows = game.obs.rows()
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            # letters, plus the symbols of non-letter monster classes:
            # @ humans, & demons, : newts and lizards, ; sea monsters, ' golems
            if not (ch.isalpha() or ch in "@&:;'") or (x, y) == hero:
                continue
            if game.obs.fact(x, y) & (Fact.PET | Fact.STATUE):
                continue
            out.append((x, y, ch))
    return out


def is_peaceful(game: Game, x: int, y: int) -> bool:
    r: Result = look(game, x, y)
    return "peaceful" in r.text or "tame" in r.text


def blocked(game: Game, rows: list[str], x: int, y: int, boulders_ok: bool,
            bad_boulders: set[tuple[int, int]]) -> bool:
    # walls and rock block; open doors are drawn as | or - in a non-gray
    # colour, so only gray wall glyphs count as walls
    ch = rows[y][x]
    if ch in " }":
        return True
    if ch == "`" and (not boulders_ok or (x, y) in bad_boulders):
        return True
    if ch in "|-":
        return game.obs.cell(x, y).color == "gray"
    return False


def bfs(game: Game, rows: list[str], start: tuple[int, int], boulders_ok: bool,
        bad_boulders: set[tuple[int, int]]) -> dict[tuple[int, int], tuple[int, int] | None]:
    parent: dict[tuple[int, int], tuple[int, int] | None] = {start: None}
    q: deque[tuple[int, int]] = deque([start])
    while q:
        cx, cy = q.popleft()
        for dx, dy in DIRS:
            nx, ny = cx + dx, cy + dy
            if not (0 <= nx < 80 and 0 <= ny < len(rows)):
                continue
            if (nx, ny) in parent or blocked(game, rows, nx, ny, boulders_ok, bad_boulders):
                continue
            parent[(nx, ny)] = (cx, cy)
            q.append((nx, ny))
    return parent


def frontier(rows: list[str], parent: dict[tuple[int, int], tuple[int, int] | None],
             visited: set[tuple[int, int]]) -> tuple[int, int] | None:
    # dict order is BFS order, so the first hit is the nearest frontier cell
    for (x, y) in parent:
        if (x, y) in visited:
            continue
        for dx, dy in DIRS:
            nx, ny = x + dx, y + dy
            if 0 <= nx < 80 and 0 <= ny < len(rows) and rows[ny][nx] == " ":
                return (x, y)
    return None


def search_spot(rows: list[str], parent: dict[tuple[int, int], tuple[int, int] | None],
                searched: list[tuple[int, int]]) -> tuple[int, int] | None:
    """Reachable cell with the most unknown cells within 3 squares, not near a spot searched before."""
    best: tuple[int, int] | None = None
    best_score = 0
    for (x, y) in parent:
        if any(max(abs(x - sx), abs(y - sy)) <= 3 for sx, sy in searched):
            continue
        score = 0
        for yy in range(max(0, y - 3), min(len(rows), y + 4)):
            for xx in range(max(0, x - 3), min(80, x + 4)):
                if rows[yy][xx] == " ":
                    score += 1
        if score > best_score:
            best, best_score = (x, y), score
    return best


def first_step(parent: dict[tuple[int, int], tuple[int, int] | None],
               hero: tuple[int, int], target: tuple[int, int]) -> tuple[int, int] | None:
    cur = target
    for _ in range(4000):
        p = parent.get(cur)
        if p is None:
            return None
        if p == hero:
            return cur
        cur = p
    return None


def main(game: Game) -> None:
    run = Run()
    last_pray = load_last_pray()
    if game.obs.stats.time is not None and game.obs.stats.time < last_pray:
        last_pray = -100000   # the turn counter went back: a new character
        save_last_pray(last_pray)
    try:
        for _ in range(DECISION_CAP):
            if game.closed or game.need is None:
                break
            r = settle(game)
            if not r.ok:
                need = game.need
                if isinstance(need, YnNeed) and "Really attack" in need.prompt:
                    game.press("n")
                elif isinstance(need, YnNeed) and "vapor cloud" in need.prompt:
                    game.press("y")
                elif isinstance(need, YnNeed) and "Really step onto" in need.prompt:
                    # anti-magic field only drains energy; other known traps are refused
                    game.press("y" if "anti-magic" in need.prompt else "n")
                elif isinstance(need, YnNeed) and any(
                        w in need.prompt for w in ("identified", "see what you had",
                                                   "attributes", "creatures vanquished",
                                                   "conduct", "dungeon overview")):
                    game.press("n")   # death questions: n keeps the tombstone coming
                elif need is None:
                    break
                else:
                    print("UNHANDLED PROMPT:", need)
                    game.cancel()
                continue

            obs = game.obs
            st = obs.stats
            hero = obs.hero
            if hero is None:
                # a gas cloud can be drawn over the hero; at the command
                # prompt the map cursor sits on the hero
                hero = obs.cursor
                if hero is None:
                    game.cancel()
                    continue
                if run.hidden % 50 == 0:
                    print("hero not drawn; using cursor", hero)
                run.hidden += 1
            depth = st.depth or 0
            turn = st.time or 0
            hp = st.hp or 0
            hpmax = st.hp_max or 1
            if hp < run.prev_hp and run.prev_hp - hp >= 3:
                print("HP %d -> %d at T%d after [%s]: %s" % (
                    run.prev_hp, hp, turn, run.label,
                    " | ".join(m.text for m in game.log.last(3))))
            run.prev_hp = hp
            xl = st.xl or 1
            hunger = st.hunger

            if depth != run.level:
                print("LEVEL depth=%d turn=%d xl=%d hp=%d/%d" % (depth, turn, xl, hp, hpmax))
                run.level = depth
                run.level_steps = 0
                run.bad_food = set()
                run.searched = []
                run.visited = set()
                run.kicks = {}
                run.searches = 0

            can_pray = turn >= 120 and turn - last_pray >= PRAY_GAP
            can_pray_sos = turn >= 120 and turn - last_pray >= SOS_GAP
            if can_pray_sos and (hp * 7 <= hpmax or hp <= 5):
                msg = pray(game)
                last_pray = game.obs.stats.time or turn
                save_last_pray(last_pray)
                print("PRAY low hp turn=%d: %s" % (turn, msg.replace("\n", " | ")))
                continue
            mons = monsters(game, hero)
            adj_all = [(mx, my, ch) for mx, my, ch in mons
                       if max(abs(mx - hero[0]), abs(my - hero[1])) == 1]
            if adj_all and run.trace < 0:
                run.trace += 1
                for ax, ay, _c in adj_all:
                    print("LOOK %s: %r" % ((ax, ay), look(game, ax, ay).text[:120]))
                print("TRACE T%d hero=%s adj=%s label=%s msgs=%s" % (
                    turn, hero, adj_all, run.label,
                    " | ".join(m.text for m in game.log.last(2))))
            hostile_adj: list[tuple[int, int]] = []
            hostile_near = False
            nearest: tuple[int, int] | None = None
            for mx, my, _ch in mons:
                dist = max(abs(mx - hero[0]), abs(my - hero[1]))
                if dist > 4:
                    continue
                if _ch == "e":
                    continue   # never melee an 'e': a floating eye's gaze paralyses the hero
                if is_peaceful(game, mx, my):
                    if dist == 1 and run.trace < 40:
                        run.trace += 1
                        print("PEACEFUL-CHECK adjacent %s: %r" % (
                            (mx, my), look(game, mx, my).text[:160]))
                    continue
                if dist == 1:
                    hostile_adj.append((mx, my))
                else:
                    hostile_near = True
                    if nearest is None:
                        nearest = (mx, my)
            if hostile_adj:
                mx, my = hostile_adj[0]
                key = DIRS[(mx - hero[0], my - hero[1])]
                run.label = "attack %s" % key
                game.press("F")
                game.press(key)
                run.waits = 0
                continue
            if hostile_near and run.waits < 4:
                run.waits += 1
                run.label = "wait for monster"
                game.press("s")
                continue
            if hostile_near and nearest is not None and run.closing < 12:
                # a ranged attacker keeps its distance: walk up to it
                run.closing += 1
                travel(game, nearest[0], nearest[1])
                continue

            if can_pray_sos and hunger in ("Weak", "Fainting"):
                msg = pray(game)
                last_pray = game.obs.stats.time or turn
                save_last_pray(last_pray)
                print("PRAY hunger turn=%d: %s" % (turn, msg.replace("\n", " | ")))
                continue
            if hunger in ("Hungry", "Weak", "Fainting") and run.eat_fail < 4:
                msg = eat(game)
                print("EAT turn=%d hunger=%s: %s" % (turn, hunger, msg.replace("\n", " | ")))
                if "no food" in msg:
                    run.eat_fail += 1
                continue
            if hunger in ("Hungry", "Weak") and run.eat_fail >= 1:
                # no food in the pack: walk to the nearest food on the map and eat it
                rows0 = obs.rows()
                par = bfs(game, rows0, hero, False, run.bad_boulders)
                food = [c for c in par if rows0[c[1]][c[0]] == "%"
                        and c != hero and c not in run.bad_food]
                if food:
                    tgt_food = food[0]
                    t0 = travel(game, tgt_food[0], tgt_food[1])
                    if game.obs.hero == tgt_food:
                        run.bad_food.add(tgt_food)
                        msg = eat_here(game)
                        print("EAT FLOOR turn=%d: %s" % (turn, msg.replace("\n", " | ")))
                    elif t0.reason == "no_progress":
                        run.bad_food.add(tgt_food)
                    continue
            if hp * 10 < hpmax * 6 and not mons:
                # rest before the next fight: search 20 turns, the count stops on any monster
                run.label = "rest"
                game.count("s", 20)
                print("REST at hp %d/%d turn=%d" % (hp, hpmax, turn))
                continue
            rows = obs.rows()
            parent = bfs(game, rows, hero, run.pushes < 8, run.bad_boulders)
            run.visited.add(hero)
            tgt = frontier(rows, parent, run.visited)
            run.level_steps += 1
            want_down = (xl >= depth + DESCEND_MARGIN or tgt is None
                         or run.level_steps > LEVEL_STEP_CAP)
            if want_down:
                d = travel_to(game, ">")
                if d.reason == "arrived":
                    # the '>' cursor key also stops on '<', so check what is underfoot
                    under = here(game).text
                    if "staircase down" in under:
                        game.press(">")
                        print("DESCEND from %d (xl %d, turn %d)" % (depth, xl, turn))
                    else:
                        print("on '<' not '>' (%s); walking on" % under[:60])
                        run.visited.add(hero)
                    continue
                if d.reason == "not_found" and tgt is None:
                    spot = search_spot(rows, parent, run.searched)
                    if spot is not None and len(run.searched) < 12:
                        run.searched.append(spot)
                        if spot != hero:
                            sp = travel(game, spot[0], spot[1])
                            if sp.reason not in ("arrived", "stopped"):
                                print("search spot unreachable:", sp.reason)
                                continue
                            if game.obs.hero != spot:
                                continue   # travel stopped short; next decision continues
                        game.count("s", 12)
                        print("SEARCH at %s (spot %d) turn=%d" % (spot, len(run.searched), turn))
                        continue
                    print("STUCK: no frontier, no '>' known, turn %d" % turn)
                    print(game.screen())
                    run.searched = []
                    run.kicks = {}
                    run.visited = {hero}   # failed targets get another try
                    run.stuck_count += 1
                    if run.stuck_count >= 3:
                        break
                    continue
                if d.reason not in ("not_found",) and not d.ok:
                    # travel refuses known traps and some squares: walk our own path
                    downs = obs.find(">")
                    if downs:
                        gt = downs[0]
                        st1 = first_step(parent, hero, gt)
                        if st1 is not None:
                            game.press(DIRS[(st1[0] - hero[0], st1[1] - hero[1])])
                            run.manual_down += 1
                            if run.manual_down % 20 == 1:
                                print("walking to '>' by hand (travel: %s)" % d.reason)
                            continue
                    print("travel_to '>' gave", d.reason)
                    continue
            if tgt is None:
                continue
            run.waits = 0
            run.closing = 0
            step = first_step(parent, hero, tgt)
            if step is not None and rows[step[1]][step[0]] in "+`0":
                # closed door (walking in opens it) or boulder (walking in pushes it);
                # travel will not route through either
                key = DIRS[(step[0] - hero[0], step[1] - hero[1])]
                tries = run.kicks.get(step, 0)
                if tries >= 10:
                    run.visited.add(tgt)
                    continue
                run.kicks[step] = tries + 1
                if rows[step[1]][step[0]] == "`":
                    run.pushes += 1
                    game.press(key)
                    if (game.obs.stats.time or 0) == turn:
                        run.bad_boulders.add(step)   # the boulder did not move
                    print("pushing boulder at", step, "turn", turn, "pushes", run.pushes)
                    continue
                run.label = "door/boulder step"
                game.press(key)
                if any("locked" in m.text for m in game.log.last(4)):
                    print("locked door at", step, "- kicking")
                    run.label = "kick"
                    game.press("^D")
                    game.press(key)
                continue
            run.label = "travel to frontier"
            t = travel(game, tgt[0], tgt[1])
            if t.ok:
                run.visited.add(tgt)
                continue
            if t.reason in ("stopped", "prompt"):
                if t.reason == "stopped" and game.obs.hero == hero:
                    run.stalls += 1
                    if run.stalls >= 4:
                        run.visited.add(tgt)
                        run.stalls = 0
                continue
            print("no way to %s: %s %s" % (tgt, t.reason, t.outcome.messages[-1:] if t.outcome.messages else ""))
            run.visited.add(tgt)
    except GameOver:
        print("GAME OVER")
    if game.ending:
        print("ENDING:", " / ".join(game.ending))
    else:
        fin = game.obs.stats
        print("END depth=%s xl=%s hp=%s/%s turn=%s hunger=%s" % (
            fin.depth, fin.xl, fin.hp, fin.hp_max, fin.time, fin.hunger))
        print(game.screen())
