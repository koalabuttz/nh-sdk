"""hk3 autopilot: explore, fight, eat, pray, descend. Long run, many turns per script run."""

from collections import Counter

from nhsdk import AckNeed, Game, MenuNeed, YnNeed

from create import main as create_character
from lib import (
    FRESH_KILLS, attack_adjacent, dlvl, eat_corpse_here, eat_food, find_glyph, frontier_path, hero, hp,
    load_state, monsters_adjacent, pray, resolve, save_state, step_toward_stairs_or_explore,
    travel, turn, walk, STAIRS_SEEN, DIRS,
)

ITERATIONS = 1200
PRAY_GAP = 1000  # a successful prayer sets prayer timeout to ~50-1000; praying sooner angers the god


def xl(game: Game) -> int:
    return int(game.obs.status_text("experience-level") or 1)


def main(game: Game) -> None:
    if isinstance(game.need, (YnNeed, MenuNeed, AckNeed)) and "Agent" not in game.screen():
        create_character(game)
    resolve(game)
    stats: Counter[str] = Counter()
    state = load_state(turn(game))
    last_hp = hp(game)[0]
    last_state = (hero(game), turn(game))
    stuck = 0
    stairs_blocked_until = -1
    corpse_tried: set[tuple[int, int]] = set()
    start_dl = dlvl(game)
    for i in range(ITERATIONS):
        resolve(game)
        here = (hero(game), turn(game))
        stuck = stuck + 1 if here == last_state else 0
        last_state = here
        if stuck >= 3:
            print("STUCK at", here, "iter", i, "msgs", [m.text for m in game.obs.messages][-2:])
            stats["stuck"] += 1
            stairs_blocked_until = i + 40
            resolve(game)
            game.keys("ms")  # forced search: plain 's' is refused next to a known monster
            resolve(game)
            stuck = 0
            continue
        cur, mx = hp(game)
        t = turn(game)
        if cur < last_hp:
            print("HP DROP", last_hp, "->", cur, "turn", t, "msgs", [m.text for m in game.obs.messages][-4:],
                  "adj", monsters_adjacent(game))
        last_hp = cur
        hunger = game.obs.status_text("hunger") or ""
        starving = "Weak" in hunger or "Faint" in hunger
        # Weak from hunger is major trouble: prayer timeout only needs to be under ~200, so a shorter gap is
        # the usual rule of thumb (guess, not verified in this SDK). HP-only prayers keep the long gap.
        gap = 300 if starving else PRAY_GAP
        can_pray = t - state["last_pray"] > gap and t > 300
        if (cur * 7 < mx or cur < 6 or starving) and can_pray:
            print("PRAY at hp", cur, "/", mx, "hunger", hunger, "turn", t)
            pray(game)
            state["last_pray"] = t
            save_state(state)
            stats["pray"] += 1
            continue
        if hunger:
            if eat_food(game):
                stats["eat"] += 1
                continue
            spot = hero(game)
            if spot in FRESH_KILLS and t - FRESH_KILLS[spot] <= 30 and eat_corpse_here(game):
                stats["eat_corpse"] += 1
                continue
            if "Hungry" in hunger or starving:
                # only corpses we killed ourselves a few turns ago: old floor corpses poison
                fresh = [p for p, t_kill in FRESH_KILLS.items() if t - t_kill <= 30 and p not in corpse_tried]
                hx, hy = hero(game)
                fresh.sort(key=lambda p: max(abs(p[0] - hx), abs(p[1] - hy)))
                if fresh and max(abs(fresh[0][0] - hx), abs(fresh[0][1] - hy)) <= 20:
                    corpse_tried.add(fresh[0])
                    travel(game, fresh[0][0], fresh[0][1])
                    stats["to_corpse"] += 1
                    continue
        if attack_adjacent(game):
            stats["attack"] += 1
            continue
        down = find_glyph(game, ">")
        want_down = (down is not None and i >= stairs_blocked_until
                     and (xl(game) * 10 >= dlvl(game) * 7 or not frontier_path(game)))
        if want_down and hero(game) in STAIRS_SEEN:
            resolve(game)
            game.press(">")
            resolve(game)
            stats["descend"] += 1
            print("descend attempt, dlvl now", dlvl(game), "turn", turn(game))
            continue
        if want_down and down is not None:
            hx, hy = hero(game)
            if max(abs(down[0] - hx), abs(down[1] - hy)) == 1:
                key = next(k for k, v in DIRS.items() if v == (down[0] - hx, down[1] - hy))
                resolve(game)
                game.press(key)
                resolve(game)
                stats["step_stairs"] += 1
            elif not travel(game, down[0], down[1]):
                stats["stairs_travel_failed"] += 1
                stairs_blocked_until = i + 15
            else:
                stats["to_stairs"] += 1
            continue
        what = step_toward_stairs_or_explore(game)
        stats[what] += 1
        if i % 150 == 0:
            print("iter", i, "dlvl", dlvl(game), "xl", xl(game), "hp", hp(game), "turn", turn(game))
    print("start dlvl", start_dl, "end dlvl", dlvl(game), "xl", xl(game), "hp", hp(game), "turn", turn(game))
    print("stats", dict(stats))
