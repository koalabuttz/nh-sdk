"""hk3 task: explore levels, fight hostile adjacent monsters, take the down stairs.

Stops at MAX_DLVL or after TOTAL_STEPS moves. Run: nhsdk run hk3 bots/hk3/dive.py
"""

from nhsdk import Game, GameOver, MenuNeed

from lib import (KEY_FOR, adjacent_monsters, dlvl, eat_here, find_char, hero, hp, hunger,
                 drop_unpaid, first_selectable, is_hostile, last_prayer, note_prayer, plan, pray, settle,
                 status_int, step_to, turn)

TOTAL_STEPS = 700
XL_DEPTH_MARGIN = 3  # max depth = experience level + this margin (a guess, see lab_log.md)
PRAY_AFTER_TURN = 300
MAX_SEARCH_SPOTS = 14
FOOD_WORDS = ("ration", "cram", "lembas", "cookie", "apple", "banana", "carrot", "tripe", "egg", "food", "pancake", "candy", "melon", "orange", "pear", "lichen", "meat", "kelp")


def kick_door(game: Game, door: tuple[int, int], pos: tuple[int, int]) -> None:
    """Kick a locked door until it is no longer a closed door (up to 6 kicks)."""
    for _ in range(6):
        game.press("^D")
        game.press(KEY_FOR[(door[0] - pos[0], door[1] - pos[1])])
        settle(game)
        print("  kick", door, "->", game.obs.cell(door[0], door[1]).char)
        if game.obs.cell(door[0], door[1]).char != "+":
            return


def wall_spots(game: Game, searched: set[tuple[int, int]]) -> frozenset[tuple[int, int]]:
    """Floor squares next to a wall, not searched yet and not near a searched square.

    The hero's square shows '@', not floor, so it is added by position.
    """
    out: set[tuple[int, int]] = set()
    rows = game.obs.rows()
    me = hero(game)
    for y in range(1, len(rows) - 1):
        for x in range(1, len(rows[y]) - 1):
            if (x, y) != me and rows[y][x] not in ".#":
                continue
            if any(abs(x - sx) <= 1 and abs(y - sy) <= 1 for sx, sy in searched):
                continue
            around = [rows[y + dy][x + dx] for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy]
            if any(ch in "|-" for ch in around):
                out.add((x, y))
            elif (x, y) == me or rows[y][x] == "#":
                # corridor square next to unknown rock: a possible hidden continuation
                if any(ch == " " for ch in around):
                    out.add((x, y))
    return frozenset(out)


def explore_level(game: Game, budget: int) -> tuple[str, int]:
    """Play on the current level until stairs are taken, stuck, or budget is spent.

    Returns (reason, steps used).
    """
    level = dlvl(game)
    visited: set[tuple[int, int]] = set()
    avoid: set[tuple[int, int]] = set()
    ignored: set[tuple[int, int, str]] = set()
    down_pos: tuple[int, int] | None = None
    searches = 0
    searched: set[tuple[int, int]] = set()
    food_done: set[tuple[int, int]] = set()
    traps: set[tuple[int, int]] = set()
    door_tries: dict[tuple[int, int], int] = {}
    last_turn = turn(game)
    idle = 0
    for i in range(budget):
        settle(game)
        if turn(game) == last_turn:
            idle += 1
            if idle > 80:
                print("  no game time passed in 80 iterations; giving up on this level")
                return "no-progress", i
        else:
            last_turn = turn(game)
            idle = 0
        pos = hero(game)
        cur, mx = hp(game)
        can_pray = turn(game) - last_prayer() > 1000 and turn(game) > PRAY_AFTER_TURN
        if mx and cur * 7 <= mx and can_pray:
            print("low hp", cur, "/", mx, "- praying")
            pray(game)
            note_prayer(game)
            continue
        if hunger(game) in ("Weak", "Fainting") and can_pray:
            print("weak from hunger - praying")
            pray(game)
            note_prayer(game)
            continue
        if hunger(game) in ("Hungry", "Weak") and any(
                "corpse" in m.text or "food" in m.text or "You see here" in m.text
                for m in game.obs.messages):
            if eat_here(game):
                continue
        if down_pos is None and find_char(game, ">"):
            down_pos = find_char(game, ">")[0]
            print("  stairs seen at", down_pos, "dlvl", level)

        if mx and cur * 2 < mx and not adjacent_monsters(game, pos):
            print("  resting at hp", cur, "/", mx)
            game.keys("s" * 20)
            settle(game)
            continue

        fought = False
        for m in adjacent_monsters(game, pos):
            ch = game.obs.cell(m[0], m[1]).char
            if (m[0], m[1], ch) in ignored:
                continue
            if not is_hostile(game, m):
                ignored.add((m[0], m[1], ch))
                continue
            before = hp(game)
            game.press(KEY_FOR[(m[0] - pos[0], m[1] - pos[1])])
            settle(game)
            print("  attack", ch, "at", m, "hp", before, "->", hp(game))
            fought = True
            break
        if fought:
            continue

        visited.add(pos)
        food = frozenset(p for p in find_char(game, "%") if p not in food_done)
        path = plan(game, pos, visited, avoid | traps, down_pos is not None, down_pos, food)
        if path is None and down_pos is not None:
            path = plan(game, pos, visited, avoid | traps, False, down_pos)
        if path is None and searches < MAX_SEARCH_SPOTS:
            spots = wall_spots(game, searched)
            path = plan(game, pos, visited, avoid, False, None, spots) if spots else None
            if path is None and not spots:
                print('  no search spots left')
            if path is not None and not path:
                searched.add(pos)
                searches += 1
                print("  searching for hidden doors at", pos, "(", searches, ")")
                game.keys("s" * 15)
                settle(game)
                avoid.clear()
                visited.clear()
                continue
        if path is None:
            return "stuck", i
        if not path:
            print("  on the stairs; descending from dlvl", level)
            game.press(">")
            settle(game)
            return "descended", i
        target = path[0]
        was_char = game.obs.cell(target[0], target[1]).char
        new_pos = step_to(game, target, pos)
        if new_pos != pos and any("You see here" in m.text for m in game.obs.messages):
            food_done.add(new_pos)
            here = " ".join(m.text for m in game.obs.messages)
            if any(w in here for w in FOOD_WORDS) and "corpse" not in here and "for sale" not in here:
                print("  picking up:", here[:80])
                game.press(",")
                if isinstance(game.need, MenuNeed):
                    first_selectable(game)
                settle(game)
        if new_pos == pos:
            now_char = game.obs.cell(target[0], target[1]).char
            if any("locked" in m.text for m in game.obs.messages):
                kick_door(game, target, pos)
                if game.obs.cell(target[0], target[1]).char == "+":
                    traps.add(target)  # still locked after kicks: never path through it
                continue
            if was_char == "+" and now_char != "+":
                continue  # a closed door opened: opening takes a turn but no move
            if was_char == "+" and door_tries.get(target, 0) < 6:
                door_tries[target] = door_tries.get(target, 0) + 1
                continue  # a door that did not open yet (stuck): try again
            # Declined a trap prompt, or something else stopped the step (a pet under a trap,
            # a monster). Keep it out of the plan for the rest of the level.
            traps.add(target)
    return "budget", budget


def max_depth(game: Game) -> int:
    return status_int(game, "experience-level") + XL_DEPTH_MARGIN


def main(game: Game) -> None:
    used = 0
    drop_unpaid(game)
    print("start: dlvl", dlvl(game), "turn", turn(game), "hp", hp(game), "max depth", max_depth(game))
    while used < TOTAL_STEPS and dlvl(game) < max_depth(game):
        try:
            reason, n = explore_level(game, TOTAL_STEPS - used)
        except GameOver:
            print("GAME OVER")
            return
        used += n
        print("level", dlvl(game), "ended:", reason, "after", n, "steps; turn", turn(game), "hp", hp(game))
        if reason != "descended":
            return
    print("done: dlvl", dlvl(game), "turn", turn(game), "hp", hp(game))
