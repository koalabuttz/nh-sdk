"""b4hk3 autoexplore: fight, pray when low, eat (corpses too), avoid the Gnomish Mines, descend.

Run: nhsdk run b4hk3 bots/b4hk3/play.py
"""

from __future__ import annotations

from collections import deque

from nhsdk import Fact, Game, GameOver, InvalidAction, Obs, YnNeed, settle, travel, travel_to

DIRS = {
    (-1, -1): "y", (0, -1): "k", (1, -1): "u",
    (-1, 0): "h", (1, 0): "l",
    (-1, 1): "b", (0, 1): "j", (1, 1): "n",
}
MAX_ACTIONS = 400
DESCEND_HP_FRAC = 0.7
REST_HP_FRAC = 0.6
WALLS = "-|"
# Map glyphs that are never a monster. Monsters use letters, and also ':' (newts, lizards),
# ';' (eels), '@' (humans, elves), '&' (demons), "'" (golems), '~' (long worm tail).
NON_MONSTER = set(" .#<>{}_+-|`^%)[(!?/=*$\"0,")
Pos = tuple[int, int]


def inb(x: int, y: int) -> bool:
    return 0 <= x < 80 and 0 <= y < 21


def passable(obs: Obs, x: int, y: int) -> bool:
    cell = obs.cell(x, y)
    ch = cell.char
    if ch in WALLS:
        return cell.color == "brown"  # an open door is drawn as - or | in brown
    return ch != " "


def is_door(obs: Obs, x: int, y: int) -> bool:
    cell = obs.cell(x, y)
    return cell.char == "+" or (cell.char in WALLS and cell.color == "brown")


def bfs(obs: Obs, start: Pos) -> tuple[dict[Pos, int], dict[Pos, Pos]]:
    dist = {start: 0}
    parent: dict[Pos, Pos] = {}
    q: deque[Pos] = deque([start])
    while q:
        x, y = q.popleft()
        for dx, dy in DIRS:
            nx, ny = x + dx, y + dy
            if not inb(nx, ny) or (nx, ny) in dist or not passable(obs, nx, ny):
                continue
            # NetHack forbids diagonal moves into or out of a door.
            if dx and dy and (is_door(obs, x, y) or is_door(obs, nx, ny)):
                continue
            dist[(nx, ny)] = dist[(x, y)] + 1
            parent[(nx, ny)] = (x, y)
            q.append((nx, ny))
    return dist, parent


def first_step(parent: dict[Pos, Pos], start: Pos, goal: Pos) -> Pos | None:
    cur = goal
    while cur in parent:
        if parent[cur] == start:
            return cur
        cur = parent[cur]
    return None


def frontier(obs: Obs, dist: dict[Pos, int], bad: set[Pos], visited: set[Pos]) -> Pos | None:
    best: tuple[int, Pos] | None = None
    for (x, y), d in dist.items():
        if d == 0 or (x, y) in bad or (x, y) in visited:
            continue
        if any(inb(x + dx, y + dy) and obs.cell(x + dx, y + dy).char == " " for dx, dy in DIRS):
            if best is None or d < best[0]:
                best = (d, (x, y))
    return best[1] if best else None


def adjacent_monsters(obs: Obs) -> list[tuple[str, Pos]]:
    out: list[tuple[str, Pos]] = []
    if obs.hero is None:
        return out
    hx, hy = obs.hero
    for (dx, dy), key in DIRS.items():
        x, y = hx + dx, hy + dy
        if not inb(x, y):
            continue
        ch = obs.cell(x, y).char
        if ch not in NON_MONSTER and not (obs.fact(x, y) & (Fact.PET | Fact.STATUE)):
            out.append((key, (x, y)))
    return out


def pray(game: Game) -> None:
    game.press("#")
    game.type("pray")
    if isinstance(game.need, YnNeed):
        game.press("y")
    settle(game)
    last = game.last
    print("prayed at T", game.obs.stats.time, ":",
          [m.text for m in last.messages] if last is not None else "?")


def eat(game: Game, underfoot_ok: bool) -> bool:
    """Eat the food ration (letter d), or a corpse underfoot only when underfoot_ok (a fresh kill)."""
    game.press("e")
    need = game.need
    if isinstance(need, YnNeed) and "eat it" in str(need.prompt):
        if underfoot_ok:
            game.press("y")
            settle(game)
            print("ate fresh corpse underfoot at T", game.obs.stats.time)
            return True
        game.press("n")
        settle(game)
        return False
    if isinstance(need, YnNeed) and need.letters and "d" in need.letters:
        game.select("d")
        settle(game)
        print("ate ration at T", game.obs.stats.time)
        return True
    if isinstance(need, YnNeed):
        game.cancel()
    settle(game)
    return False


def mines_check(game: Game) -> bool:
    """True when the overview (Ctrl-O, free) says this level is in the Gnomish Mines."""
    game.press("^o")
    text = game.text()
    game.cancel()
    settle(game)
    header = ""
    for line in text.splitlines():
        if line and not line.startswith(" "):
            header = line  # a dungeon heading, e.g. "The Gnomish Mines:"
        if "You are here" in line:
            return header.startswith("The Gnomish Mines")
    return False


def main(game: Game) -> None:
    bad: set[Pos] = set()
    visited: set[Pos] = set()
    food_bad: set[Pos] = set()
    skip_down: dict[int, set[Pos]] = {}
    peaceful: set[Pos] = set()
    no_food_turn = -10_000
    last_rest_turn = -10_000
    last_pray_turn = -10_000
    explored = False
    mines_up_count = 0
    retried_bad = False
    searched: dict[Pos, int] = {}
    probed: set[Pos] = set()
    down_known: dict[int, set[Pos]] = {}
    last_kill: tuple[Pos, int] | None = None
    search_rounds = 0
    skip_pending: int | None = None
    depth_seen = game.obs.stats.depth or 1
    last_hp = game.obs.stats.hp or 0
    acts = 0
    print("start:", game.screen()[-160:])
    try:
        while acts < MAX_ACTIONS:
            r = settle(game)
            if not r.ok:
                need = game.need
                if isinstance(need, YnNeed):
                    ans = "y" if ("vapor" in str(need.prompt) or "web" in str(need.prompt)) else "n"
                    print("answering", ans, "to:", need.prompt)
                    game.press(ans)
                else:
                    print("question, cancelling:", r.reason)
                    game.cancel()
                acts += 1
                continue
            obs = game.obs
            st = obs.stats
            hp = st.hp or 0
            hpmax = st.hp_max or 1
            turn = st.time or 0
            depth = st.depth or 1
            xl = st.xl or 1
            if depth != depth_seen:
                depth_seen = depth
                if skip_pending == depth and obs.hero is not None:
                    skip_down.setdefault(depth, set()).add(obs.hero)
                    skip_pending = None
                bad.clear()
                retried_bad = False
                probed.clear()
                visited.clear()
                food_bad.clear()
                peaceful.clear()
                explored = False
                print("arrived Dlvl", depth, "T", turn, "XL", xl, "HP", hp, "/", hpmax)
                if depth >= 2 and mines_check(game) and mines_up_count < 3:
                    print("this is the Gnomish Mines: going back up to find the main '>'")
                    mines_up_count += 1
                    skip_pending = depth - 1
                    game.press("<")
                    acts += 1
                    continue
            if hp < last_hp or acts % 20 == 0:
                peaceful.clear()  # hurt, or re-check after a while: stop ignoring monsters
            if len(adjacent_monsters(obs)) >= 2:
                peaceful.clear()  # a group is around us: fight, do not ignore
            last_hp = hp
            adj = adjacent_monsters(obs)
            # Low HP in a fight: pray if the timeout has run down (major trouble below 1/7).
            major_trouble = hp < 5 or hp * 7 < hpmax
            if adj and major_trouble and turn > 300 and turn - last_pray_turn > 1000:
                pray(game)
                last_pray_turn = turn
                acts += 1
                continue
            if st.hunger in ("Weak", "Fainting") and turn - last_pray_turn > 1000:
                pray(game)
                last_pray_turn = turn
                acts += 1
                continue
            if st.hunger in ("Hungry", "Weak", "Fainting") and turn - no_food_turn > 200 and not adj:
                recent = last_kill is not None and turn - last_kill[1] <= 50
                if recent and obs.hero is not None and last_kill is not None and obs.hero != last_kill[0] \
                        and max(abs(last_kill[0][0] - obs.hero[0]), abs(last_kill[0][1] - obs.hero[1])) == 1:
                    dd = (last_kill[0][0] - obs.hero[0], last_kill[0][1] - obs.hero[1])
                    game.press(DIRS[dd])  # step onto the fresh corpse first
                    acts += 1
                    continue
                fresh = recent and last_kill is not None and obs.hero == last_kill[0]
                if not eat(game, fresh):
                    no_food_turn = turn
                acts += 1
                continue
            if not adj and hp < REST_HP_FRAC * hpmax and turn - last_rest_turn >= 0:
                game.count("s", 20)  # rest; the count stops when a monster comes into view
                acts += 1
                last_rest_turn = game.obs.stats.time or turn
                continue
            # A floating eye (blue e) paralyses a melee attacker: never hit it, walk around.
            hostile = [(k, p) for k, p in adj if obs.cell(*p).char != "e"]
            if hostile:
                key, mon = hostile[0]
                game.press(key)
                acts += 1
                if game.last is not None and any("kill" in m.text for m in game.last.messages):
                    last_kill = (mon, game.obs.stats.time or turn)
                if isinstance(game.need, YnNeed):
                    game.press("n")  # "Really attack?": peaceful, so wait a turn and let it move
                    if isinstance(game.need, YnNeed) is False and not game.closed:
                        game.press("s")
                    acts += 1
                    print("peaceful at", mon, "- waiting")
                continue
            # A '>' under the hero is not drawn, so remember the stairs once seen.
            down_known.setdefault(depth, set()).update(obs.find(">"))
            downs = sorted(p for p in down_known[depth] if p not in skip_down.get(depth, set()))
            want_down = (hp >= DESCEND_HP_FRAC * hpmax and xl >= depth + 2) or explored
            if want_down and downs and obs.hero is not None:
                if obs.hero == downs[0]:
                    game.press(">")
                    acts += 1
                    print("descended from Dlvl", depth, "T", turn)
                    continue
                res = travel(game, downs[0][0], downs[0][1])
                acts += 1
                if res.reason in ("no_progress", "not_at_command"):
                    bad.add(downs[0])
                continue
            me = obs.hero
            if me is None:
                game.press("s")
                acts += 1
                continue
            visited.add(me)
            dist, parent = bfs(obs, me)
            tgt = frontier(obs, dist, bad, visited)
            if tgt is None and bad and not retried_bad:
                print("no frontier; clearing", len(bad), "bad targets and retrying")
                bad.clear()
                retried_bad = True
                continue
            if tgt is None:
                # Standing in a doorway or at a corridor end: the unknown square beside us may be
                # open floor. Step into it once (a wall costs no time).
                probe = [(dx, dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                         if inb(me[0] + dx, me[1] + dy) and obs.cell(me[0] + dx, me[1] + dy).char == " "
                         and (me[0] + dx, me[1] + dy) not in probed]
                if probe:
                    dx, dy = probe[0]
                    probed.add((me[0] + dx, me[1] + dy))
                    game.press(DIRS[(dx, dy)])
                    acts += 1
                    continue
                if not explored:
                    print("no frontier left on Dlvl", depth, "T", turn, "hp", hp, "/", hpmax,
                          "reachable", len(dist), "visited", len(visited))
                explored = True
                if not downs and not down_known.get(depth):
                    # The '>' can be under an object or monster, which the map does not show.
                    res = travel_to(game, ">")
                    acts += 1
                    print("travel_to '>' on explored level:", res.reason)
                    if res.reason == "arrived":
                        game.press(">")
                        acts += 1
                        continue
                    if res.reason != "not_found":
                        continue
                    # Hidden passages: search where much of the map around us is still unknown.
                    def unknown_around(p: Pos) -> int:
                        return sum(1 for ddx in range(-2, 3) for ddy in range(-2, 3)
                                   if inb(p[0] + ddx, p[1] + ddy)
                                   and obs.cell(p[0] + ddx, p[1] + ddy).char == " ")
                    deads = [p for p in dist if searched.get(p, 0) < 3 and unknown_around(p) >= 8]
                    if not deads or search_rounds >= 30:
                        print("explored, no down stairs, nothing left to search; stopping")
                        return
                    dead = max(deads, key=lambda p: (unknown_around(p), -dist[p]))
                    if me == dead:
                        game.count("s", 15)
                        search_rounds += 1
                        searched[dead] = searched.get(dead, 0) + 1
                        print("searched at dead end", dead, "round", search_rounds, "T", game.obs.stats.time)
                        bad.clear()
                        acts += 1
                        continue
                    res = travel(game, dead[0], dead[1])
                    acts += 1
                    if res.reason in ("no_progress", "not_at_command") and game.obs.hero != dead:
                        searched[dead] = 3
                    continue
                acts += 1
                continue
            res = travel(game, tgt[0], tgt[1])
            acts += 1
            if res.reason in ("no_progress", "not_at_command"):
                step = first_step(parent, me, tgt)
                if step is None:
                    bad.add(tgt)
                    continue
                k = DIRS[(step[0] - me[0], step[1] - me[1])]
                game.press(k)
                acts += 1
                last = game.last
                if last is not None and any("locked" in m.text for m in last.messages):
                    game.press("^D")
                    game.press(k)
                    acts += 2
                if game.obs.hero == me:
                    bad.add(tgt)
    except (GameOver, InvalidAction) as exc:
        print("game over or refused:", exc)
    print("end:", game.ending)
    print(game.screen())


