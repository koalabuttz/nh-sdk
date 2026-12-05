"""Step 3: go down this level. Fight what is adjacent, heal by force bolt or prayer, else travel on.

Rules (revised after character 1 died resting next to a cave spider):
- Any adjacent hostile is fought, every pass. No give-up list.
- At HP under 60% with a hostile adjacent, cast force bolt (needs 5 Pw).
- Rest only when no hostile is adjacent and HP is under 50%.
- Pray only at HP under 1/7 of max, and at most once per 1000 turns.
- Travel to '>' (remembered if the hero stands on it) then press '>'; otherwise
  travel to the nearest frontier at least 3 squares away. At most 400 passes.
"""

from nhsdk import AckNeed, Game, KeyNeed, YnNeed

from lib import (adjacent_doors, adjacent_monsters, attack_dir, eat_from_pack,
                 find_char, force_bolt, frontier, hero_pos, open_door, pick_up_here,
                 pray, travel)

DONE: set[tuple[int, int]] = set()
STAIRS: list[tuple[int, int]] = []  # remembered: the hero stands on '>' and hides it
TRIES: dict[tuple[int, int], int] = {}
NO_DOOR: set[tuple[int, int]] = set()
BAD_CORPSE = ("kobold", "cockatrice", "chickatrice", "zombie", "mummy", "ghoul", "dog", "cat", "orc", "gnome", "dwarf", "human", "elf", "green slime")
NO_FOOD_UNTIL = 0  # pass number before which we do not try to eat again
FOOD_TRIED: set[tuple[int, int]] = set()
LAST_PRAY_TURN = -10_000  # character 2 starts with no prayer used; set per character


def frac(obs_val: str | None, max_val: str | None) -> float:
    try:
        return int(obs_val or 0) / max(1, int(max_val or 1))
    except ValueError:
        return 1.0


def turn_now(game: Game) -> int:
    try:
        return int(game.obs.status_text("time") or 0)
    except ValueError:
        return 0


MAX_LEVELS = 3  # descend up to this many levels in one run, then stop


def main(game: Game) -> None:
    global LAST_PRAY_TURN, NO_FOOD_UNTIL
    levels = 0
    for i in range(400):
        need = game.need
        if need is None:
            print("episode closed at pass", i)
            return
        if isinstance(need, YnNeed):
            game.press("n")
            continue
        if isinstance(need, AckNeed):
            game.ack()
            continue
        if not isinstance(need, KeyNeed):
            game.cancel()
            continue
        obs = game.obs
        hero = hero_pos(obs)
        hp = frac(obs.status_text("hitpoints"), obs.status_text("hitpoints-max"))
        foes = adjacent_monsters(obs)
        if hp < 1 / 7 and turn_now(game) - LAST_PRAY_TURN > 1000:
            print("pass", i, "EMERGENCY pray at hp", obs.status_text("hitpoints"))
            pray(game)
            LAST_PRAY_TURN = turn_now(game)
            continue
        if foes and hero is not None:
            print("pass", i, "foe", foes[0], "hp", obs.status_text("hitpoints"))
            if hp < 0.6 and force_bolt(game, foes[0], hero):
                print("  force bolt")
            else:
                attack_dir(game, hero, foes[0])
            continue
        doors = [d for d in adjacent_doors(obs) if d not in NO_DOOR]
        if doors and hero is not None:
            msg = open_door(game, hero, doors[0])
            print("pass", i, "door", doors[0], "->", msg)
            if "no door" in msg or "already" in msg:
                NO_DOOR.add(doors[0])  # a spellbook or an open doorway, not a closed door
            continue
        hunger = (obs.status_text("hunger") or "").strip() or None  # status text is padded
        if hunger is not None and i >= NO_FOOD_UNTIL:
            if hunger in ("Weak", "Fainting", "Fainted") and turn_now(game) - LAST_PRAY_TURN > 1000:
                print("pass", i, "hunger:", hunger, "-> pray")
                pray(game)
                LAST_PRAY_TURN = turn_now(game)
                continue
            msg = eat_from_pack(game)
            print("pass", i, "hunger:", hunger, "-> eat:", msg)
            if "anything to eat" in msg:
                NO_FOOD_UNTIL = i + 30  # nothing in the pack: look for food on the floor
                food = find_char(obs, "%")
                if food is not None and food not in FOOD_TRIED:
                    FOOD_TRIED.add(food)
                    travel(game, *food)
                    if hero_pos(game.obs) == food:
                        # Look first: skip corpses that are dangerous to a human wizard.
                        game.press(":")
                        look = " ".join(m.text for m in game.obs.messages)
                        print("  look:", look)
                        if any(b in look for b in BAD_CORPSE):
                            print("  skipping: dangerous")
                            continue
                        # Try eating what lies here (a corpse asks "eat it?"), else pick it up.
                        msg2 = eat_from_pack(game)
                        print("  at food, eat here:", msg2)
                        if "anything to eat" in msg2 or "not hungry" in msg2.lower():
                            print("  pick up:", pick_up_here(game))
            continue
        if hp < 0.5:
            print("pass", i, "low hp, nothing adjacent, resting")
            game.keys("20s")
            continue
        down = find_char(obs, ">")
        if down is not None:
            STAIRS[:] = [down]
        elif STAIRS:
            down = STAIRS[0]
        if down is not None:
            if hero == down:
                print("pass", i, "on stairs, descending")
                game.press(">")
                levels += 1
                print("now on Dlvl", game.obs.status_text("dungeon-level"), "levels this run:", levels)
                if levels >= MAX_LEVELS or game.need is None:
                    print(game.screen())
                    return
                DONE.clear()
                STAIRS.clear()
                TRIES.clear()
                NO_DOOR.clear()
                FOOD_TRIED.clear()
                continue
            travel(game, *down)
            continue
        target = frontier(obs, DONE, min_dist=3) or frontier(obs, DONE, min_dist=1)
        if target is None:
            print("pass", i, "no unvisited frontier; stopping")
            print(game.screen())
            return
        TRIES[target] = TRIES.get(target, 0) + 1
        if TRIES[target] >= 2:
            DONE.add(target)
        travel(game, *target)
        if hero_pos(game.obs) == target:
            DONE.add(target)
    print(game.screen())
