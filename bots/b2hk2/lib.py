"""hk2 helper library shared by my scripts (stays inside bots/hk2)."""

from __future__ import annotations

from collections import deque

from nhsdk import Game, KeyNeed, YnNeed, MenuNeed, AckNeed, LineNeed, PositionNeed

DIRS = {
    "h": (-1, 0), "j": (0, 1), "k": (0, -1), "l": (1, 0),
    "y": (-1, -1), "u": (1, -1), "b": (-1, 1), "n": (1, 1),
}
DELTA_TO_KEY = {v: k for k, v in DIRS.items()}
PASSABLE = set(".#<>{_\"+|-") - set("|-")  # floor, corridor, stairs, fountain, altar, open door, doorway
FLOOR = set(".#<>_{")
MONSTER_CHARS = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ&@':;~")


def pos(game: Game) -> tuple[int, int]:
    # The cursor is not always on the hero (e.g. after a travel prompt), so
    # look for the '@' glyph first.
    ats = game.obs.find("@")
    if ats:
        return ats[0]
    c = game.obs.cursor
    return c if c is not None else (0, 0)


def handle_prompts(game: Game, limit: int = 30) -> None:
    """Clear blocking prompts (acks, menus, yes/no) until a command prompt or closed."""
    for _ in range(limit):
        need = game.need
        if need is None or (isinstance(need, KeyNeed) and need.kind == "command"):
            return
        if isinstance(need, AckNeed):
            game.ack()
        elif isinstance(need, YnNeed):
            game.press("n")
        elif isinstance(need, MenuNeed):
            game.select([])
        elif isinstance(need, LineNeed):
            game.cancel()
        elif isinstance(need, PositionNeed):
            game.cancel()
        else:
            game.cancel()


def _num(v: str | None, default: int = 0) -> int:
    import re
    m = re.search(r"-?\d+", v or "")
    return int(m.group(0)) if m else default


def hp(game: Game) -> tuple[int, int]:
    return _num(game.obs.status_text("hitpoints")), _num(game.obs.status_text("hitpoints-max"), 1)


def turn(game: Game) -> int:
    import re
    m = re.search(r"\d+", game.obs.status_text("time") or "")
    return int(m.group(0)) if m else 0


def adjacent_monsters(game: Game) -> list[tuple[int, int, str]]:
    x, y = pos(game)
    out = []
    rows = game.obs.rows()
    for (dx, dy), k in DELTA_TO_KEY.items():
        nx, ny = x + dx, y + dy
        if 0 <= ny < len(rows) and 0 <= nx < 80:
            ch = rows[ny][nx]
            if ch in MONSTER_CHARS and ch not in "@F":  # F molds have passive damage; never melee them
                out.append((nx, ny, k))
    return out


def fight_adjacent(game: Game) -> bool:
    mons = adjacent_monsters(game)
    if not mons:
        return False
    _, _, k = mons[0]
    game.press(k)
    handle_prompts(game)
    return True


def travel(game: Game, x: int, y: int) -> None:
    """Use the game's travel command to walk to (x, y)."""
    game.press("_")
    if isinstance(game.need, PositionNeed):
        game.position(x, y)
    handle_prompts(game)


VISITED: set[tuple[int, int]] = set()


def walkable(game: Game, x: int, y: int, ch: str) -> bool:
    """Can the hero stand here? Items, monsters, stairs and floor yes; walls no; boulders and traps no."""
    if ch in " `^F":
        return False
    if ch in "|-":
        return game.obs.cell(x, y).color == "brown"  # open door; gray is wall
    return True


def bfs_frontier(game: Game) -> tuple[int, int] | None:
    """Nearest reachable walkable square we have not stood on yet that touches unknown space.

    Corridor walls stay blank forever, so "touches blank" alone is not enough:
    a square counts as unexplored only if we have never stood on it.
    """
    rows = game.obs.rows()
    start = pos(game)
    VISITED.add(start)
    seen = {start}
    q = deque([start])
    while q:
        x, y = q.popleft()
        if (x, y) not in VISITED:
            for dx, dy in DIRS.values():
                nx, ny = x + dx, y + dy
                if 0 <= ny < 21 and 0 <= nx < 80 and rows[ny][nx] == " ":
                    return (x, y)
        for dx, dy in DIRS.values():
            nx, ny = x + dx, y + dy
            if 0 <= ny < 21 and 0 <= nx < 80 and (nx, ny) not in seen:
                if walkable(game, nx, ny, rows[ny][nx]):
                    seen.add((nx, ny))
                    q.append((nx, ny))
    return None


import json as _json
from pathlib import Path as _Path

_MEMO_PATH = _Path(__file__).with_name("memo.json")


def _load_memo() -> dict[int, tuple[int, int]]:
    if not _MEMO_PATH.exists():
        return {}
    raw = _json.loads(_MEMO_PATH.read_text())
    return {int(k): (int(v[0]), int(v[1])) for k, v in raw.items()}


DOWN_MEMO: dict[int, tuple[int, int]] = _load_memo()


def remember_down(level: int, xy: tuple[int, int]) -> None:
    """Keep the downstairs position across runs (objects can hide the '>' glyph)."""
    DOWN_MEMO[level] = xy
    _MEMO_PATH.write_text(_json.dumps({str(k): list(v) for k, v in DOWN_MEMO.items()}))


def dlvl(game: Game) -> int:
    import re
    m = re.search(r"\d+", game.obs.status_text("dungeon-level") or "")
    return int(m.group(0)) if m else 0


def stairs_down(game: Game) -> tuple[int, int] | None:
    """Downstairs on this level. Remembered, because an object or corpse on the stairs hides the '>' glyph."""
    s = game.obs.find(">")
    if s:
        if DOWN_MEMO.get(dlvl(game)) != s[0]:
            remember_down(dlvl(game), s[0])
        return s[0]
    m = DOWN_MEMO.get(dlvl(game))
    if m is not None and game.obs.cell(m[0], m[1]).char == " ":
        # Unknown square: the memo is from an earlier character (the dungeon differs per game).
        DOWN_MEMO.pop(dlvl(game), None)
        return None
    return m


NO_FOOD = False


def eat_if_hungry(game: Game) -> bool:
    """Eat food ration d when Hungry. The prompt lists the legal letters; if d is missing, stop trying."""
    global NO_FOOD
    h = (game.obs.status_text("hunger") or "").lower()
    if NO_FOOD or not any(w in h for w in ("hungry", "weak", "faint")):
        return False
    game.press("e")
    if not isinstance(game.need, YnNeed) or "[d" not in game.need.prompt:
        # No food prompt: the game said there is nothing to eat (or only a corpse question).
        if isinstance(game.need, YnNeed):
            game.cancel()
        handle_prompts(game)
        NO_FOOD = True
        print("no food left; msgs", [m.text for m in game.obs.messages][-2:], "hunger", h)
        return False
    game.press("d")
    handle_prompts(game)
    print("ate; hunger was", h)
    return True


def terrain_downstairs(game: Game) -> tuple[int, int] | None:
    """Ask #terrain for the known map without objects, so a '>' under an item shows."""
    game.press("#")
    if isinstance(game.need, LineNeed):
        game.type("terrain")
    if isinstance(game.need, MenuNeed):
        rows = game.menu_rows()
        sel = [r for r in rows if r.selectable]
        if sel:
            game.select([sel[0]])
    found = None
    for _ in range(4):
        need = game.need
        if need is None:
            break
        if isinstance(need, KeyNeed) and need.kind == "command":
            break
        # The terrain map is shown as a page of rows or on the map itself.
        if found is None and game.obs.find(">"):
            found = game.obs.find(">")[0]
        handle_prompts(game)
    if found is None and game.obs.find(">"):
        found = game.obs.find(">")[0]
    if found is not None:
        remember_down(dlvl(game), found)
    return found


_STATE_PATH = _Path(__file__).with_name("state.json")


def _state() -> dict[str, int]:
    if not _STATE_PATH.exists():
        return {}
    return {str(k): int(v) for k, v in _json.loads(_STATE_PATH.read_text()).items()}


def last_pray() -> int:
    return _state().get("last_pray", -10**9)


def set_last_pray(t: int) -> None:
    st = _state()
    st["last_pray"] = t
    _STATE_PATH.write_text(_json.dumps(st))


FRESH_CORPSES: list[tuple[int, int, int]] = []  # (x, y, turn killed)


def note_kill(game: Game, x: int, y: int) -> None:
    """Call after an attack on (x, y): if a corpse now shows there, remember it as fresh food."""
    ch = game.obs.rows()[y][x]
    if ch == "%":
        FRESH_CORPSES.append((x, y, turn(game)))


def eat_corpse_here(game: Game) -> bool:
    game.press("e")
    if isinstance(game.need, YnNeed) and "corpse" in game.need.prompt:
        game.press("y")
        handle_prompts(game)
        print("ate corpse:", [m.text for m in game.obs.messages][-2:])
        return True
    handle_prompts(game)
    return False


def kick_locked_door(game: Game) -> bool:
    """If a closed door is adjacent and the game said it is locked, kick it open."""
    msgs = " ".join(m.text for m in game.obs.messages[-4:])
    if "locked" not in msgs:
        return False
    x, y = pos(game)
    rows = game.obs.rows()
    for k, (dx, dy) in DIRS.items():
        nx, ny = x + dx, y + dy
        if rows[ny][nx] == "+":
            game.press("^D")
            if isinstance(game.need, KeyNeed):
                game.press(k)
            handle_prompts(game)
            print("kicked door", k, [m.text for m in game.obs.messages][-2:])
            return True
    return False
