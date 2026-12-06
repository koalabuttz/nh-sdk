"""Explore Dlvl with the travel command, fight what is adjacent, descend when ready."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from finish import finish_if_dead  # noqa: E402
from kit import (  # noqa: E402
    descend, eat_if_hungry, explore_step, fight_adjacent, load_state,
    DOOR_TRIES, KILLS, adjacent_monsters, eat_fresh_corpse, elbereth, hp_low, pray,
    pray_ok, save_state, search_at_dead_end, dead_ends, monsters_in_view,
    search_here,
)
from nhsdk import Game, LineNeed, PositionNeed, YnNeed, settle  # noqa: E402

STEPS = 300


def main(game: Game) -> None:
    state = load_state(game)
    skip: set[tuple[int, int]] = set()
    failed: set[tuple[int, int]] = set()
    searches = 0
    searched: set[tuple[int, int]] = set()
    rests = 0
    log: list[str] = []
    depth = game.obs.stats.depth
    settle(game)
    for step in range(STEPS):
        if game.closed:
            break
        settle(game)
        need = game.need
        if isinstance(need, YnNeed) and "vapor" in need.prompt:
            game.press("y")
            log.append("stepped into vapor")
            continue
        here = game.obs.hero
        if here == state.get("last_pos"):
            stuck = int(state.get("stuck", 0) or 0) + 1  # type: ignore[call-overload]
        else:
            stuck = 0
        state["last_pos"] = here
        state["stuck"] = stuck
        if stuck >= 40:
            log.append("STUCK at %s for 40 steps; stopping" % (here,))
            break
        if isinstance(game.need, (PositionNeed, LineNeed)):
            game.cancel()
            settle(game)
        if isinstance(game.need, YnNeed) and "eat" in game.need.prompt:
            game.cancel()
            settle(game)
        if not game.at_command:
            print("not at command, stopping:", game.need)
            break
        st = game.obs.stats
        if st.depth != depth:
            depth = st.depth
            skip.clear()
            failed.clear()
            DOOR_TRIES.clear()
        if st.hp is not None and st.hp_max is not None and st.hp <= max(5, st.hp_max // 7) and pray_ok(game, state):
            log.append("PRAY: " + pray(game, state))
            continue
        if hp_low(game, 0.4) and adjacent_monsters(game) and not state.get("engraved_at_%s" % st.time):
            state["engraved_at_%s" % st.time] = True
            log.append("ELBERETH at hp %s/%s: %s" % (st.hp, st.hp_max, elbereth(game)))
            continue
        hungry = st.hunger in ("Hungry", "Weak", "Fainting")
        if st.hunger == "Weak" or st.hunger == "Fainting":
            if pray_ok(game, state, gap=500):
                log.append("PRAY for hunger: " + pray(game, state))
                continue
        if st.hunger is None and KILLS and eat_fresh_corpse(game):
            log.append("ate fresh corpse at T%s" % st.time)
            continue
        if hungry and st.hunger != "Hungry" and pray_ok(game, state):
            log.append("PRAY for hunger: " + pray(game, state))
            continue
        now = st.time or 0
        if hungry and int(state.get("no_food_until", 0) or 0) <= now:  # type: ignore[call-overload]
            if eat_if_hungry(game):
                log.append("ate at T%s" % now)
            else:
                state["no_food_until"] = now + 100
                log.append("no food at T%s (%s)" % (now, st.hunger))
            continue
        swings, notes = fight_adjacent(game)
        if swings:
            log.append("fight %d: %s" % (swings, "; ".join(notes)))
            continue
        if st.hp is not None and st.hp_max is not None and st.hp < st.hp_max // 2 and rests < 25 \
                and not monsters_in_view(game):
            rests += 1
            game.count("s", 20)
            settle(game)
            log.append("rest at T%s hp %s/%s" % (game.obs.stats.time, game.obs.stats.hp, st.hp_max))
            continue
        arrived = int(state.get("arrived_T", 0) or 0)  # type: ignore[call-overload]
        if st.depth != state.get("arrived_depth"):
            state["arrived_depth"] = st.depth
            state["arrived_T"] = now
            arrived = now
        ready = st.xl is not None and st.depth is not None and st.xl >= st.depth
        healthy = st.hp is not None and st.hp_max is not None and st.hp >= st.hp_max * 0.7
        if ready and healthy and descend(game):
            log.append("descended to %s at XL%s" % (game.obs.stats.depth, game.obs.stats.xl))
            continue
        r = explore_step(game, skip, failed)
        if r is None and failed:
            failed.clear()
            continue
        if r is None and not state.get("cleared_at_%s" % st.depth):
            # Once per level: forget the squares we stood on and look again.
            state["cleared_at_%s" % st.depth] = True
            skip.clear()
            failed.clear()
            log.append("cleared skip sets on Dlvl%s; dead ends=%s" % (st.depth, dead_ends(game)[:6]))
            continue
        if r is None:
            if descend(game):
                log.append("descended by known stairs when the level was explored")
                continue
            if searches >= 12:
                log.append("nothing left to explore after %d searches" % searches)
                break
            searches += 1
            if not search_at_dead_end(game, searched):
                search_here(game)
            skip.clear()
            log.append("searched at T%s (round %d)" % (game.obs.stats.time, searches))
            continue
        if r.reason not in ("arrived", "stopped"):
            log.append("explore: %s target=%s msgs=%s need=%s" % (r.reason, r.target, r.outcome.text[:80], r.need))
    finish_if_dead(game)
    save_state(state)
    s = game.obs.stats
    print("T%s Dlvl%s XL%s HP%s/%s hunger=%s" % (s.time, s.depth, s.xl, s.hp, s.hp_max, s.hunger))
    print("\n".join(log[-60:]))
    print(game.screen())
