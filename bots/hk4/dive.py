import sys
from typing import Any
sys.path.insert(0, "/home/user/nh-sdk/bots/hk4")
from nhsdk import Game
from lib import DIRS, adjacent_letters, clear_prompts, hp, hero, pray, where

LEVELS_PER_RUN = 3
REST_BELOW = 0.75     # rest to this fraction before digging (no monster adjacent)
PRAY_BELOW = 1 / 7    # major trouble threshold; prayer timeout starts near 300
PRAY_TURN = 110       # prayer timeout drops to <=200 around here


def free_step(game: Game) -> None:
    hx, hy = hero(game)
    for (dx, dy), key in DIRS.items():
        if game.obs.cell(hx + dx, hy + dy).char == ".":
            game.press(key)
            return


def turn(game: Game) -> int:
    return int(game.obs.status_text("time") or 0)


def dig_one_level(game: Game, st: dict[str, Any]) -> str:
    moved = False
    for _ in range(150):
        clear_prompts(game)
        if game.closed:
            return "closed"
        if game.need is None or game.need.kind != "command":
            continue
        cur, mx = hp(game)
        adj = adjacent_letters(game)
        if cur <= mx * PRAY_BELOW and not st["prayed"] and turn(game) >= PRAY_TURN:
            print("praying at hp", cur, mx, "turn", turn(game))
            pray(game)
            st["prayed"] = True
            continue
        if adj:
            game.press(adj[0][0])      # fight: no resting beside a monster
            continue
        if cur < mx * REST_BELOW and st["rests"] < 30:
            st["rests"] += 1
            game.keys("20s")
            continue
        game.press("a"); game.press("e"); game.press(">")
        clear_prompts(game)
        texts = " | ".join(m.text for m in game.obs.messages)
        if "too hard" in texts and not moved:
            free_step(game)
            moved = True
            continue
        if "fall through" in texts:
            st["rests"] = 0
            return "fell"
    return "budget"


def main(game: Game) -> None:
    print("start", game.obs.status_text("dungeon-level"), hp(game), "turn", turn(game))
    st: dict[str, Any] = {"prayed": False, "rests": 0}
    result = ""
    for _ in range(LEVELS_PER_RUN):
        result = dig_one_level(game, st)
        print(result, game.obs.status_text("dungeon-level"), hp(game), "turn", turn(game))
        if result != "fell":
            break
    print("end", where(game))
    print("\n".join(m.text for m in game.obs.messages))
