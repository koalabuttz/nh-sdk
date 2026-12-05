"""Explore the level until '>' is seen, then descend.

Order each loop: pray if nearly dead (rarely), fight adjacent monsters (never a
floating eye), retreat-rest when hurt (approach a ranged attacker if we are
being hit), otherwise walk to the nearest unexplored frontier.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nhsdk import Game, GameOver
from lib import (find_char, me, settle, hp, hp_max, turn, fight_adjacent, travel,
                 frontier, pray, adjacent_monsters, fightable, DIRS, cell, is_door,
                 hungry, hunger_text, eat_food)

STEPS = 400
HERE = os.path.dirname(os.path.abspath(__file__))
PRAYER_FILE = os.path.join(HERE, "prayer_turn.txt")


def last_prayer() -> int:
    try:
        with open(PRAYER_FILE) as f:
            return int(f.read().strip())
    except (OSError, ValueError):
        return -10000


def note_prayer(t: int) -> None:
    with open(PRAYER_FILE, "w") as f:
        f.write(str(t))


def visible_monsters(game: Game) -> list[tuple[int, int]]:
    rows = game.obs.rows()
    out: list[tuple[int, int]] = []
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if c.isalpha() and c != "@":
                out.append((x, y))
    return out


def main(game: Game) -> None:
    bad: set[tuple[int, int]] = set()
    visited: set[tuple[int, int]] = set()
    kicks: dict[tuple[int, int], int] = {}
    known_down: tuple[int, int] | None = None
    searches = 0
    last_hp = hp(game)
    last_eat_try = -1000
    no_food = False
    searched_items = False
    for i in range(STEPS):
        try:
            settle(game)
            if game.need is None:
                print("episode over"); return
            if any("staircase down here" in m.text for m in game.obs.messages):
                game.press(">")
                settle(game)
                if "dungeon-level" in game.obs.status:
                    print("descended (msg) ->", game.obs.status_text("dungeon-level")); return
            htxt = hunger_text(game)
            weak = htxt in ("Weak", "Fainting", "Fainted")
            if htxt in ("Hungry", "Weak", "Fainting", "Fainted") and not adjacent_monsters(game) \
                    and turn(game) - last_eat_try > 30:
                last_eat_try = turn(game)
                ok = eat_food(game)
                print("hunger", htxt, "eat:", ok, "turn", turn(game))
                if ok:
                    continue
                no_food = True
            low = hp(game) <= max(5, hp_max(game) // 7)
            t = turn(game)
            if (low or (weak and no_food)) and t >= 300 and t - last_prayer() > 1000:
                print("PRAY low", low, "weak", weak, "hp", hp(game), "turn", t)
                pray(game)
                note_prayer(turn(game))
                continue
            fights = fightable(game)
            if fights:
                print("fight", fights, "hp", hp(game))
                fight_adjacent(game)
                last_hp = hp(game)
                continue
            if adjacent_monsters(game):
                # only a floating eye is next to us: move away from it
                px, py = me(game)
                for dx, dy in DIRS:
                    if cell(game, px + dx, py + dy) in ".#":
                        game.press(DIRS[(dx, dy)]); settle(game); break
                continue
            if hp(game) < hp_max(game) * 0.6:
                px, py = me(game)
                if hp(game) < last_hp and visible_monsters(game):
                    # being hit from range: close in on the nearest visible letter
                    target = min(visible_monsters(game), key=lambda m: max(abs(m[0] - px), abs(m[1] - py)))
                    print("closing on ranged", target, "hp", hp(game))
                    travel(game, target[0], target[1])
                else:
                    game.keys("20s")
                    settle(game)
                last_hp = hp(game)
                continue
            last_hp = hp(game)
            downs = find_char(game, ">")
            if downs:
                known_down = downs[0]
            if known_down is not None:
                x, y = known_down
                if me(game) != (x, y):
                    travel(game, x, y)
                    if me(game) != (x, y):
                        bad.add((x, y))
                        known_down = None
                    continue
                game.press(">")
                settle(game)
                if "dungeon-level" in game.obs.status:
                    print("descended ->", game.obs.status_text("dungeon-level")); return
                known_down = None
                continue
            px, py = me(game)
            adj_door = None
            for dx, dy in DIRS:
                if is_door(game, px + dx, py + dy):
                    adj_door = (dx, dy); break
            if adj_door is not None:
                door = (px + adj_door[0], py + adj_door[1])
                tries = kicks.get(door, 0)
                if any("locked" in m.text for m in game.obs.messages) and tries < 8:
                    kicks[door] = tries + 1
                    game.press("^D")
                    game.press(DIRS[adj_door])
                    print("kick door", door, tries + 1)
                else:
                    game.press(DIRS[adj_door])
                settle(game)
                if tries >= 8:
                    bad.add(door)
                continue
            visited.add((px, py))
            fr = [f for f in frontier(game) if f not in bad and f not in visited]
            if not fr:
                # items can hide a staircase: walk over unvisited item squares once
                items = [(x, y) for y, r in enumerate(game.obs.rows())
                         for x, c in enumerate(r)
                         if c in ")([%*?!/=\"`$" and (x, y) not in visited]
                if items and not searched_items:
                    items.sort(key=lambda f: max(abs(f[0] - px), abs(f[1] - py)))
                    ix, iy = items[0]
                    print("item sweep to", (ix, iy))
                    travel(game, ix, iy)
                    visited.add((ix, iy))
                    if any("staircase down" in m.text for m in game.obs.messages):
                        print("staircase under item")
                    if len(visited) > 0 and all(p in visited for p in items):
                        searched_items = True
                    continue
                print("no new frontier at", (px, py), "; searching 15")
                game.keys("15s"); settle(game)
                searches += 1
                if searches % 3 == 0:
                    visited.clear(); bad.clear()
                continue
            fr.sort(key=lambda f: max(abs(f[0] - px), abs(f[1] - py)))
            tx, ty = fr[0]
            travel(game, tx, ty)
            if me(game) == (px, py):
                bad.add((tx, ty))
        except GameOver:
            print("game over"); return
    print("end steps; dlvl", game.obs.status_text("dungeon-level"),
          "hp", hp(game), "/", hp_max(game), "turn", turn(game), "pos", me(game))
