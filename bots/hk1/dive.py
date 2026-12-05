"""hk1 dive: explore the current level, fight what is adjacent, go down.

One run plays a bounded number of loop iterations, then returns so the
agent can read the result. Stops early at death or when the game closes.
"""

from typing import Dict, List, Set

from nhsdk import Game, GameOver, InvalidAction

from lib import (
    Pos, adjacent_monsters, bfs_path, cell_at, dlvl, eat, find_char,
    BLOCKED, STATUES, fight_adjacent, food_on_map, tick_pet_skip, frontier_goal, kick_locked_door, hero_pos, hp_pair, msgs, pray, settle,
    status, turn, walk_path,
)

ITERATIONS = 800
FOOD = "d"  # food ration (inventory letter from the start kit)


def min_xl_for(level: int) -> int:
    """Experience level wanted before going below this dungeon level."""
    return 1 + level // 2


def main(game: Game) -> None:
    down_known: Set[Pos] = set()
    visited: Set[Pos] = set()
    level = dlvl(game)
    start_level = dlvl(game)
    last_pray = -10000
    no_food_until = -1
    iters = 0
    stuck = 0
    log: List[str] = []
    last_turn = turn(game)
    try:
        for _ in range(ITERATIONS):
            iters += 1
            tick_pet_skip()
            if game.need is None:
                break
            settle(game)
            if game.need is None:
                break
            hp, mx = hp_pair(game)
            t = turn(game)
            hunger = status(game, "hunger")
            weak = bool(hunger) and (hunger or "").strip() in ("Weak", "Fainting", "Fainted")
            low = hp <= max(5, mx // 6)
            if (low or weak) and t - last_pray > 800 and t > 100:
                print("%s at turn %d (hp %d/%d, hunger %s): praying"
                      % ("LOW HP" if low else "WEAK", t, hp, mx, hunger))
                print("  ", pray(game))
                last_pray = t
                continue
            if hunger and hunger.strip() in ("Hungry", "Weak", "Faint") and t >= no_food_until:
                fp = food_on_map(game)
                if fp and len(fp) <= 60 and not adjacent_monsters(game):
                    log.append("to-food %d" % len(fp))
                    walk_path(game, fp, 60)
                    continue
                res = eat(game, FOOD)
                print("eating:", res)
                log.append("eat")
                if "anything to eat" in res or "no food" in res:
                    no_food_until = t + 100
                continue
            if fight_adjacent(game):
                log.append("fight")
                continue
            if hp * 10 < mx * 6 and not adjacent_monsters(game):
                # rest: search in place, ten turns at a time
                log.append("rest")
                for _ in range(10):
                    game.press("s")
                    settle(game)
                    if game.need is None or adjacent_monsters(game):
                        break
                continue
            o = game.obs
            me = hero_pos(game)
            if dlvl(game) != level:
                level = dlvl(game)
                visited = set()
                down_known = set()
                BLOCKED.clear()
                STATUES.clear()
            visited.add(me)
            for p in find_char(o, ">"):
                down_known.add(p)
            if me in down_known:
                level_now = dlvl(game)
                xl = int(status(game, "experience-level") or "1")
                if xl >= min_xl_for(level_now) or not _frontier_left(game, visited):
                    game.press(">")
                    settle(game)
                    down_known = set()
                    print("descended %d -> %d (xl %d, hp %d/%d, turn %d)"
                          % (level_now, dlvl(game), xl, hp, mx, turn(game)))
                    continue
            # walk toward a known down staircase if we want to descend
            xl = int(status(game, "experience-level") or "1")
            want_down = xl >= min_xl_for(dlvl(game)) or not _frontier_left(game, visited)
            if down_known and want_down:
                path = bfs_path(o, me, lambda p: p in down_known)
                if path:
                    log.append("to-stairs %d" % len(path))
                    walk_path(game, path, 60)
                    continue
            path = bfs_path(o, me, frontier_goal(o, visited))
            if path:
                # Explore in a burst: re-plan after each walk without a full
                # loop pass, so corridors (one new square per step) go fast.
                for _ in range(15):
                    log.append("explore %d" % len(path))
                    walk_path(game, path, 25)
                    if "locked" in msgs(game):
                        log.append("kick")
                        kick_locked_door(game)
                    if game.need is None or adjacent_monsters(game):
                        break
                    visited.add(hero_pos(game))
                    o = game.obs
                    path = bfs_path(o, hero_pos(game), frontier_goal(o, visited))
                    if not path or len(path) > 30:
                        break
            else:
                print("no frontier on dlvl %d; searching" % dlvl(game))
                for _ in range(10):
                    if game.need is None or adjacent_monsters(game):
                        break
                    game.press("s")
                    settle(game)
            t2 = turn(game)
            if t2 == last_turn:
                stuck += 1
                if stuck > 40:
                    print("no turn progress for 40 iterations; stopping")
                    print("last actions:", log[-8:])
                    print("last msgs:", msgs(game))
                    print(game.screen())
                    break
            else:
                stuck = 0
                last_turn = t2
    except GameOver as e:
        print("game over:", e)
    except InvalidAction as e:
        print("invalid action:", e.code, e.action)
    hp, mx = hp_pair(game)
    kinds: Dict[str, int] = {}
    for entry in log:
        k = entry.split(" ")[0]
        kinds[k] = kinds.get(k, 0) + 1
    print("action counts:", kinds)
    print("last actions:", log[-6:])
    print("END iters=%d dlvl %d -> %d xl=%s hp=%d/%d turn=%d closed=%s"
          % (iters, start_level, dlvl(game),
             status(game, "experience-level"), hp, mx, turn(game),
             game.closed))


def _frontier_left(game: Game, visited: Set[Pos]) -> bool:
    return bool(bfs_path(game.obs, hero_pos(game), frontier_goal(game.obs, visited)))
