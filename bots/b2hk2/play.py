"""hk2: explore, fight, eat, pray, descend. Run with: nhsdk run hk2 bots/hk2/play.py"""

from nhsdk import Game, YnNeed
from lib import (pos, handle_prompts, hp, turn, adjacent_monsters, travel,
                 bfs_frontier, stairs_down, dlvl, eat_if_hungry, DELTA_TO_KEY,
                 VISITED, last_pray, set_last_pray, note_kill, FRESH_CORPSES,
                 eat_corpse_here, walkable, kick_locked_door)
import lib

STEPS = 200


def pray_if_low(game: Game) -> bool:
    cur, mx = hp(game)
    weak = "weak" in (game.obs.status_text("hunger") or "").lower()
    if not weak and (cur * 7 > mx and cur >= 6):
        return False
    if turn(game) < 300 or turn(game) - last_pray() < 1000:
        return False
    print("praying at hp", cur, "/", mx, "weak" if weak else "")
    set_last_pray(turn(game))
    game.press("#")
    game.type("pray")
    # The confirmation must be answered 'y' BEFORE any generic prompt handling.
    if isinstance(game.need, YnNeed):
        game.press("y")
    handle_prompts(game)
    print("pray msgs:", [m.text for m in game.obs.messages][-3:])
    return True


def fresh_corpse_target(game: Game) -> tuple[int, int] | None:
    t = turn(game)
    for x, y, killed in FRESH_CORPSES:
        if t - killed < 40 and game.obs.rows()[y][x] == "%":
            return (x, y)
    return None


def main(game: Game) -> None:
    handle_prompts(game)
    start_turn = turn(game)
    cur_dlvl = dlvl(game)
    stuck = 0
    last_attack: tuple[int, int] | None = None
    for step in range(STEPS):
        if game.closed:
            print("episode closed")
            return
        handle_prompts(game)
        if last_attack is not None:
            note_kill(game, last_attack[0], last_attack[1])
            last_attack = None
        if pray_if_low(game):
            continue
        if eat_if_hungry(game):
            continue
        hunger = (game.obs.status_text("hunger") or "").lower()
        if lib.NO_FOOD and any(w in hunger for w in ("hungry", "weak", "faint")):
            target = fresh_corpse_target(game)
            if target is not None:
                here = pos(game)
                if here == target:
                    if eat_corpse_here(game):
                        FRESH_CORPSES[:] = [c for c in FRESH_CORPSES if (c[0], c[1]) != target]
                        continue
                    FRESH_CORPSES[:] = [c for c in FRESH_CORPSES if (c[0], c[1]) != target]
                else:
                    travel(game, target[0], target[1])
                    continue
        if kick_locked_door(game):
            continue
        mons = adjacent_monsters(game)
        if mons:
            mx, my, k = mons[0]
            print("attack", k, "hp", hp(game))
            last_attack = (mx, my)
            game.press(k)
            handle_prompts(game)
            continue
        cur, mx_hp = hp(game)
        if cur * 2 < mx_hp:
            # Low HP and nothing adjacent: rest a few turns (search) before moving on.
            print("resting at hp", cur, "/", mx_hp)
            game.keys("s" * 5)
            handle_prompts(game)
            continue
        down = stairs_down(game)
        # Do not dive faster than the character levels: XL should be at least the dungeon level.
        xl = int(lib._num(game.obs.status_text("experience-level"), 1))
        if down is not None and xl < dlvl(game) and bfs_frontier(game) is not None:
            down = None
        if down is not None:
            here = pos(game)
            if here == down:
                print("descending at turn", turn(game), "from", dlvl(game))
                game.press(">")
                handle_prompts(game)
                if dlvl(game) != cur_dlvl:
                    print("now on dlvl", dlvl(game))
                    return
                continue
            print("travel to stairs", down)
            travel(game, down[0], down[1])
            continue
        f = bfs_frontier(game)
        if f is None:
            stuck += 1
            if stuck > 4:
                print("nothing left to explore")
                break
            print("no frontier; searching (stuck", stuck, ")")
            VISITED.clear()
            game.keys("s" * 10)
            handle_prompts(game)
            continue
        before = pos(game)
        travel(game, f[0], f[1])
        if pos(game) == before:
            x, y = before
            dx = (f[0] > x) - (f[0] < x)
            dy = (f[1] > y) - (f[1] < y)
            if (dx, dy) in DELTA_TO_KEY:
                game.press(DELTA_TO_KEY[(dx, dy)])
                handle_prompts(game)
    print(game.screen())
    print("turns used", turn(game) - start_turn)
