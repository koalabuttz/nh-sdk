"""hk1 helpers: prompt handling, map search, movement, fighting, eating, praying.

Everything here is built on the public Game API. Nothing reaches into SDK
internals.
"""

from __future__ import annotations

from collections import deque
from typing import Callable, Deque, Dict, List, Optional, Set, Tuple

from nhsdk import AckNeed, Cell, Game, GameOver, InvalidAction, KeyNeed
from nhsdk import LineNeed, MenuNeed, Obs, PositionNeed, YnNeed

Pos = Tuple[int, int]

# Direction keys: key -> (dx, dy). Number pad is off, so vi-keys.
DIRS: Dict[str, Pos] = {
    "h": (-1, 0), "l": (1, 0), "k": (0, -1), "j": (0, 1),
    "y": (-1, -1), "u": (1, -1), "b": (-1, 1), "n": (1, 1),
}
DIAG = {"y", "u", "b", "n"}


def hero_pos(game: Game) -> Pos:
    o = game.obs
    if o.cursor is not None:
        return (o.cursor[0], o.cursor[1])
    found = o.find("@")
    return found[0] if found else (0, 0)


def settle(game: Game, limit: int = 60) -> None:
    """Answer any blocking prompt safely until the game wants a key again.

    --More-- and text: ack. Yes/no: 'n' (never confirm an attack on a
    peaceful, never confirm a dangerous action by default). Menus, lines and
    positions: cancel.
    """
    for _ in range(limit):
        need = game.need
        if need is None:
            return
        if isinstance(need, KeyNeed):
            return
        if isinstance(need, AckNeed):
            game.ack()
        elif isinstance(need, YnNeed):
            game.press("n")
        elif isinstance(need, (MenuNeed, LineNeed, PositionNeed)):
            game.cancel()
        else:
            return


def msgs(game: Game) -> str:
    return " | ".join(m.text for m in game.obs.messages)


def status(game: Game, name: str) -> Optional[str]:
    return game.obs.status_text(name)


def hp_pair(game: Game) -> Tuple[int, int]:
    cur = status(game, "hitpoints")
    mx = status(game, "hitpoints-max")
    try:
        return (int(cur or "0"), int(mx or "1"))
    except ValueError:
        return (0, 1)


def dlvl(game: Game) -> int:
    v = status(game, "dungeon-level") or "Dlvl:0"
    try:
        return int(v.split(":")[-1].strip())
    except ValueError:
        return 0


def turn(game: Game) -> int:
    try:
        return int(status(game, "time") or "0")
    except ValueError:
        return 0


def cell_at(o: Obs, p: Pos) -> Cell:
    return o.cell(p[0], p[1])


def is_door(c: Cell) -> bool:
    return c.char in "+|-" and c.color == "brown"


def is_wall(c: Cell) -> bool:
    return c.char in "|- " and not is_door(c)


MONSTER_CHARS = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ&@;:'")


def is_monster(c: Cell) -> bool:
    return c.char in MONSTER_CHARS and c.color != "none" and c.char not in "|-"


def passable(c: Cell) -> bool:
    ch = c.char
    if ch == " ":
        return False
    if is_door(c):
        return True  # closed or open door: moving in opens or enters it
    if ch in "|-":
        return False
    if ch in "^}":  # traps and water: avoid
        return False
    if ch == "+":  # spellbook-looking glyph off a door: treat as object
        return True
    if is_monster(c):
        return False  # monsters block paths; they are fought when adjacent
    return True


# Moves the game refused (no turn passed, hero did not move), such as a
# diagonal step out of a doorway the hero is standing in (its own square shows
# '@', so the door cannot be seen). Learned per run.
BLOCKED: Set[Tuple[Pos, Pos]] = set()


def can_step(o: Obs, a: Pos, b: Pos) -> bool:
    if (a, b) in BLOCKED:
        return False
    dx, dy = b[0] - a[0], b[1] - a[1]
    if dx and dy:
        if is_door(cell_at(o, a)) or is_door(cell_at(o, b)):
            return False
    return True


def neighbors(o: Obs, p: Pos) -> List[Tuple[str, Pos]]:
    out: List[Tuple[str, Pos]] = []
    for key, (dx, dy) in DIRS.items():
        q = (p[0] + dx, p[1] + dy)
        if not (0 <= q[0] < 80 and 0 <= q[1] < 21):
            continue
        out.append((key, q))
    return out


def bfs_path(o: Obs, start: Pos, goal: Callable[[Pos], bool]) -> Optional[List[str]]:
    """Shortest key path from start to the first square satisfying goal.

    Goal squares need not be passable themselves (for example a monster or a
    '>' seen through a door), but every square before it must be passable.
    """
    prev: Dict[Pos, Tuple[Pos, str]] = {}
    seen = {start}
    q: Deque[Pos] = deque([start])
    while q:
        p = q.popleft()
        for key, n in neighbors(o, p):
            if n in seen:
                continue
            if not can_step(o, p, n):
                continue
            if goal(n):
                prev[n] = (p, key)
                path = [key]
                cur = p
                while cur != start:
                    cur, k = prev[cur][0], prev[cur][1]
                    path.append(k)
                path.reverse()
                return path
            if not passable(cell_at(o, n)) and n not in STATUES:
                continue
            seen.add(n)
            prev[n] = (p, key)
            q.append(n)
    return None


def frontier_goal(o: Obs, visited: Optional[Set[Pos]] = None) -> Callable[[Pos], bool]:
    """Known walkable squares next to unknown ' ' that the hero has not stood on.

    Corridor rock stays ' ' forever, so visited squares are excluded; otherwise
    every corridor square would be a frontier.
    """
    def goal(p: Pos) -> bool:
        c = cell_at(o, p)
        if not passable(c) or is_monster(c):
            return False
        if visited is not None and p in visited:
            return False
        for _, (dx, dy) in DIRS.items():
            x, y = p[0] + dx, p[1] + dy
            if 0 <= x < 80 and 0 <= y < 21 and o.cell(x, y).char == " ":
                return True
        return False
    return goal


def find_char(o: Obs, chars: str) -> List[Pos]:
    out: List[Pos] = []
    for y, row in enumerate(o.cells):
        for x, c in enumerate(row):
            if c.char in chars and len(c.char) == 1:
                out.append((x, y))
    return out


def fightable(c: Cell) -> bool:
    """Molds (F) hurt the hero when touched, except lichens (bright green)."""
    if c.char == "F":
        return c.color == "brightgreen"
    # '@' is included: hostile elves and humans exist. The game asks
    # "Really attack?" for peacefuls and settle() answers no.
    return is_monster(c)


# Squares where a "monster" turned out to be a statue (statues are drawn with
# the monster letter). Reset per run; dive.py fills it in.
STATUES: Set[Pos] = set()


# After a "fight" step that moved the hero, the monster was really a pet (moving
# into a pet swaps places). For a few iterations ignore pet letters, otherwise
# the loop swaps with the pet forever. Pets here: kitten f, little dog d, pony u.
PET_SKIP = [0]
PET_LETTERS = set("fdu")


def tick_pet_skip() -> None:
    if PET_SKIP[0] > 0:
        PET_SKIP[0] -= 1


def adjacent_monsters(game: Game) -> List[str]:
    """Keys of directions that hold a visible monster next to the hero."""
    o = game.obs
    me = hero_pos(game)
    keys: List[str] = []
    for key, q in neighbors(o, me):
        if q in STATUES:
            continue
        c = cell_at(o, q)
        if PET_SKIP[0] > 0 and c.char in PET_LETTERS:
            continue
        if fightable(c):
            keys.append(key)
    return keys


def step(game: Game, key: str) -> None:
    game.press(key)
    settle(game)


def walk_path(game: Game, path: List[str], max_steps: int = 200) -> int:
    """Walk a key path, stopping if a monster is next to the hero or HP drops."""
    n = 0
    hp0, _ = hp_pair(game)
    for key in path:
        if game.need is None or n >= max_steps:
            break
        if adjacent_monsters(game):
            break
        hp, mx = hp_pair(game)
        if hp < hp0:
            break  # hurt during the walk: let the loop fight or pray
        before = hero_pos(game)
        t_before = turn(game)
        step(game, key)
        n += 1
        after = hero_pos(game)
        if after == before and turn(game) == t_before:
            # refused without a turn: remember the move so the planner avoids it
            target = (before[0] + DIRS[key][0], before[1] + DIRS[key][1])
            BLOCKED.add((before, target))
            break
        if after == before:
            break
    return n


def fight_adjacent(game: Game) -> bool:
    """Attack one adjacent monster. Returns True if an attack was made.

    If the game says the target is a statue, remember the square so the
    planner walks around it instead of attacking it forever.
    """
    keys = adjacent_monsters(game)
    if not keys:
        return False
    key = keys[0]
    me = hero_pos(game)
    target = (me[0] + DIRS[key][0], me[1] + DIRS[key][1])
    step(game, key)
    text = msgs(game)
    if "statue" in text or "harmlessly" in text:
        STATUES.add(target)
        print("statue at", target, "-> ignoring:", text[:80])
    elif hero_pos(game) != me:
        PET_SKIP[0] = 4  # we moved without a statue: it was a pet swap
    return True


def kick_locked_door(game: Game) -> bool:
    """If a locked door '+' is next to the hero, kick it open (^D, direction)."""
    o = game.obs
    me = hero_pos(game)
    for key, q in neighbors(o, me):
        c = cell_at(o, q)
        if c.char == "+" and is_door(c) and can_step(o, me, q):
            for _ in range(6):
                game.press("^D")
                if isinstance(game.need, KeyNeed):
                    game.press(key)
                settle(game)
                if cell_at(game.obs, q).char != "+":
                    return True
            return False
    return False


def pray(game: Game) -> str:
    """Pray (#pray, confirm y). Returns the message line after praying."""
    settle(game)
    game.press("#")
    if isinstance(game.need, LineNeed):
        game.type("pray")
    settle_confirm(game)
    settle(game)
    return msgs(game)


def settle_confirm(game: Game) -> None:
    """Answer 'Are you sure you want to pray?' with y."""
    for _ in range(5):
        need = game.need
        if isinstance(need, YnNeed) and "pray" in need.prompt.lower():
            game.press("y")
            return
        if need is None or isinstance(need, KeyNeed):
            return
        if isinstance(need, AckNeed):
            game.ack()
        else:
            return


def eat(game: Game, letter: str) -> str:
    """Press 'e' and answer: 'y' to a floor corpse prompt, else the food letter."""
    settle(game)
    game.press("e")
    for _ in range(4):
        need = game.need
        if isinstance(need, YnNeed):
            if "eat it" in need.prompt.lower():
                game.press("y")
            elif "eat" in need.prompt.lower() and (
                    need.choices is None or letter in need.choices):
                game.press(letter)
            else:
                game.cancel()
                return "no food: %s" % need.prompt
        else:
            break
        settle(game)
    settle(game)
    return msgs(game)


def food_on_map(game: Game) -> List[str]:
    """Walk keys toward the nearest visible '%' (a corpse or food item)."""
    o = game.obs
    me = hero_pos(game)
    path = bfs_path(o, me, lambda p: o.cell(p[0], p[1]).char == "%" and p != me)
    return path or []


def safe_step_sequence(game: Game, path: List[str]) -> None:
    walk_path(game, path)


def try_act(game: Game, fn: Callable[[], None]) -> bool:
    try:
        fn()
        return True
    except InvalidAction as e:
        print("invalid action:", e.code, e.action)
        return False


__all__ = [
    "Pos", "DIRS", "hero_pos", "settle", "msgs", "status", "hp_pair", "dlvl",
    "turn", "cell_at", "is_door", "is_monster", "passable", "bfs_path",
    "frontier_goal", "find_char", "adjacent_monsters", "step", "walk_path",
    "fight_adjacent", "kick_locked_door", "pray", "eat", "food_on_map", "try_act", "GameOver",
]
