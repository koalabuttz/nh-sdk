"""hk3's own helpers. Not part of the SDK (see friction.md for why each exists)."""

from __future__ import annotations

import re
from collections import deque

from nhsdk import AckNeed, Game, GameOver, KeyNeed, LineNeed, MenuNeed, PositionNeed, YnNeed
from nhsdk.wire import Cell

Pos = tuple[int, int]

DIRS: dict[str, Pos] = {
    "h": (-1, 0), "j": (0, 1), "k": (0, -1), "l": (1, 0),
    "y": (-1, -1), "u": (1, -1), "b": (-1, 1), "n": (1, 1),
}
KEY_FOR: dict[Pos, str] = {v: k for k, v in DIRS.items()}
MONSTER_CHARS = set("@&';:")
BLOCKED_CHARS = set(" `0}")  # traps are walkable; step_to confirms "Really step onto" when healthy
MAP_W = 80
MAP_H = 21


# ---------------------------------------------------------------- menus


def pick_menu(game: Game, pattern: str) -> bool:
    """Select the first selectable menu row whose text matches the regex."""
    if not isinstance(game.need, MenuNeed):
        return False
    for row in game.menu_rows():
        if row.selectable and re.search(pattern, row.text):
            game.select([row])
            return True
    return False


def first_selectable(game: Game) -> bool:
    if not isinstance(game.need, MenuNeed):
        return False
    for row in game.menu_rows():
        if row.selectable:
            game.select([row])
            return True
    return False


# ---------------------------------------------------------------- status


def hunger(game: Game) -> str:
    return (game.obs.status_text("hunger") or "").strip()


def status_int(game: Game, name: str) -> int:
    text = game.obs.status_text(name) or ""
    m = re.search(r"-?\d+", text)
    return int(m.group(0)) if m else 0


def dlvl(game: Game) -> int:
    return status_int(game, "dungeon-level")


def hp(game: Game) -> tuple[int, int]:
    return status_int(game, "hitpoints"), status_int(game, "hitpoints-max")


def turn(game: Game) -> int:
    return status_int(game, "time")


# ---------------------------------------------------------------- prompts


def settle(game: Game) -> None:
    """Answer --More--, text windows, and stray prompts until the game wants a command.

    Yes/no questions get "n" (the cautious answer: "Really attack?", "Pick up?").
    Menus and lines get cancelled. Raises GameOver if the episode closes.
    """
    for _ in range(200):
        need = game.need
        if need is None:
            raise GameOver("episode closed while settling")
        if isinstance(need, KeyNeed):
            return
        if isinstance(need, AckNeed):
            game.ack()
        elif isinstance(need, YnNeed):
            print("  [settle] answering n to:", need.prompt)
            game.press("n")
        else:
            game.cancel()
    raise RuntimeError("settle did not reach a command prompt")


def pray(game: Game) -> None:
    settle(game)
    game.press("#")
    if isinstance(game.need, LineNeed):
        game.type("pray")
    for _ in range(12):
        need = game.need
        if need is None:
            return
        if isinstance(need, YnNeed):
            game.press("y")
        elif isinstance(need, AckNeed):
            game.ack()
        else:
            break
    settle(game)


# ---------------------------------------------------------------- map


_LAST_HERO: list[Pos] = []


def hero(game: Game) -> Pos:
    """The hero's square. The cursor is NOT reliable: after farlook it stays on the monster
    looked at (seen in a shop, where the shopkeeper is also '@'). With several '@' on the
    map, take the one nearest the last known hero square."""
    cands = game.obs.find("@")
    if len(cands) == 1:
        pos = cands[0]
    elif _LAST_HERO:
        last = _LAST_HERO[0]
        pos = min(cands, key=lambda c: abs(c[0] - last[0]) + abs(c[1] - last[1])) if cands else last
    else:
        cur = game.obs.cursor
        pos = cur if cur is not None and cur in cands else cands[0]
    _LAST_HERO[:] = [pos]
    return pos


def is_door(c: Cell) -> bool:
    return c.char in "+|-" and c.color == "brown"


def is_monster(c: Cell) -> bool:
    return c.char.isalpha() or c.char in MONSTER_CHARS


def walkable(c: Cell) -> bool:
    if is_monster(c) or c.char in BLOCKED_CHARS:
        return False
    if is_door(c):
        return True
    return c.char not in "-|"


def in_map(x: int, y: int) -> bool:
    return 0 <= x < MAP_W and 0 <= y < MAP_H


def cell_at(game: Game, p: Pos) -> Cell:
    return game.obs.cell(p[0], p[1])


def find_char(game: Game, ch: str) -> list[Pos]:
    return game.obs.find(ch)


def adjacent_monsters(game: Game, pos: Pos) -> list[Pos]:
    out: list[Pos] = []
    for dx, dy in DIRS.values():
        x, y = pos[0] + dx, pos[1] + dy
        if in_map(x, y) and is_monster(cell_at(game, (x, y))):
            out.append((x, y))
    return out


def plan(game: Game, start: Pos, visited: set[Pos], avoid: set[Pos],
         want_stairs: bool, down_pos: Pos | None,
         targets: frozenset[Pos] = frozenset()) -> list[Pos] | None:
    """Shortest walk to the nearest goal: the down stairs if wanted and known,
    else the nearest unvisited walkable square next to unknown ground or a corridor.
    Returns the squares after start, or None when nothing is reachable."""
    if want_stairs and down_pos == start:
        return []
    if start in targets:
        return []
    prev: dict[Pos, Pos | None] = {start: None}
    q: deque[Pos] = deque([start])
    goal: Pos | None = None
    while q:
        cur = q.popleft()
        if cur != start:
            c = cell_at(game, cur)
            stairs = want_stairs and (c.char == ">" or cur == down_pos)
            if cur in targets:
                goal = cur
                break
            frontier = (not targets and (not want_stairs or down_pos is None)) and cur not in visited and (
                c.char == "#" or any(
                    in_map(cur[0] + dx, cur[1] + dy)
                    and cell_at(game, (cur[0] + dx, cur[1] + dy)).char == " "
                    for dx, dy in DIRS.values()))
            if stairs or frontier:
                goal = cur
                break
        cc = cell_at(game, cur)
        for dx, dy in DIRS.values():
            nxt = (cur[0] + dx, cur[1] + dy)
            if not in_map(*nxt) or nxt in prev or nxt in avoid:
                continue
            nc = cell_at(game, nxt)
            if not walkable(nc):
                if not (want_stairs and nc.char == ">"):
                    continue
            if dx != 0 and dy != 0 and (is_door(cc) or is_door(nc)):
                continue
            prev[nxt] = cur
            q.append(nxt)
    if goal is None:
        return None
    path: list[Pos] = []
    p: Pos | None = goal
    while p is not None and p != start:
        path.append(p)
        p = prev[p]
    path.reverse()
    return path


def step_to(game: Game, nxt: Pos, cur: Pos) -> Pos:
    """Press the direction key toward an adjacent square. Returns the new hero square.

    A known trap asks "Really step onto ...?": say yes while HP is at least 40%.
    """
    d = (nxt[0] - cur[0], nxt[1] - cur[1])
    game.press(KEY_FOR[d])
    need = game.need
    if isinstance(need, YnNeed) and "Really step" in need.prompt:
        cur_hp, mx = hp(game)
        ok = mx > 0 and cur_hp * 5 >= mx * 2  # at least 40% HP
        print("  trap prompt:", need.prompt, "->", "y" if ok else "n")
        game.press("y" if ok else "n")
    settle(game)
    return hero(game)


def look_at(game: Game, p: Pos) -> str:
    """Farlook (;) at a square. Returns the description line, or '' if none."""
    settle(game)
    game.press(";")
    need = game.need
    if isinstance(need, PositionNeed):
        game.position(p[0], p[1])
    else:
        game.cancel()
        settle(game)
        return ""
    text = " | ".join(m.text for m in game.obs.messages)
    settle(game)
    return text


# Monsters with passive damage or paralysis that a melee loop must never hit.
# Char 1 died to a blue jelly (passive cold) on Dlvl 6 after my loop kept attacking it.
DO_NOT_MELEE = ("jelly", "mold", "floating eye", "acid blob")


def is_hostile(game: Game, p: Pos) -> bool:
    """True if it is fair to melee: not tame, peaceful, a statue, or a passive-damage monster."""
    desc = look_at(game, p)
    # Match the monster's own name in parentheses; the generic class text ("a fungus or mold")
    # would wrongly match every F.
    name = desc[desc.rfind("(") :] if "(" in desc else desc
    if any(word in name for word in DO_NOT_MELEE):
        print("  not meleeing:", name[:80])
        return False
    return not ("tame" in desc or "peaceful" in desc or "statue" in desc)


PRAYER_FILE = __import__("os").path.join(__import__("os").path.dirname(__file__), "last_prayer.txt")


def last_prayer() -> int:
    """Turn of our last prayer, kept in a file: each nhsdk run is a new process."""
    try:
        with open(PRAYER_FILE) as fh:
            return int(fh.read().strip())
    except (OSError, ValueError):
        return -10_000


def note_prayer(game: Game) -> None:
    with open(PRAYER_FILE, "w") as fh:
        fh.write(str(turn(game)))


def eat_here(game: Game) -> bool:
    """Eat the food item or corpse on this square if the game offers it. Returns True if eaten."""
    settle(game)
    game.press("e")
    for _ in range(5):
        need = game.need
        if isinstance(need, YnNeed) and "eat it" in need.prompt:
            print("  eating:", need.prompt)
            game.press("y")
            settle(game)
            return True
        if isinstance(need, YnNeed):
            print("  eat prompt declined:", need.prompt)
            game.cancel()
        elif isinstance(need, AckNeed):
            game.ack()
        else:
            break
    settle(game)
    return False


def drop_unpaid(game: Game) -> int:
    """Drop every item the inventory marks unpaid (picked up in a shop). Returns the count."""
    settle(game)
    game.press("i")
    letters: list[str] = []
    if isinstance(game.need, MenuNeed):
        for row in game.menu_rows():
            if row.key is not None and "unpaid" in row.text:
                letters.append(chr(row.key))
        game.cancel()
    settle(game)
    for letter in letters:
        game.press("d")
        if isinstance(game.need, YnNeed):
            game.press(letter)
        settle(game)
        print("  dropped unpaid item", letter)
    return len(letters)
