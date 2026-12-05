"""hk3 helpers, shared by the scripts in this folder (sys.path has this dir)."""

from __future__ import annotations

import json
import re
from collections import deque
from pathlib import Path

from nhsdk import AckNeed, Game, KeyNeed, LineNeed, MenuNeed, PositionNeed, YnNeed

DIRS: dict[str, tuple[int, int]] = {
    "h": (-1, 0), "l": (1, 0), "k": (0, -1), "j": (0, 1),
    "y": (-1, -1), "u": (1, -1), "b": (-1, 1), "n": (1, 1),
}
# Map glyphs a hero can stand on or path through (doors handled by autoopen).
WALKABLE = set(".#<>_{^+'|-")  # '|' and '-' are open doors here; walls checked below
FLOOR = set(".#<>_{^'") | set("!?/=\"([)%*$:;,&")
MONSTER_CHARS = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ@&':;I")  # I = remembered unseen monster  # 'F' handled by colour
NEVER_MELEE = set("e")  # floating eye: paralysis. Molds (F) are skipped by colour in monsters_adjacent.


def hero(game: Game) -> tuple[int, int]:
    c = game.obs.cursor
    if c is not None:
        return c
    return game.obs.find("@")[0]


def hp(game: Game) -> tuple[int, int]:
    cur = game.obs.status_text("hitpoints")
    mx = game.obs.status_text("hitpoints-max")
    return int(cur or 0), int(mx or 1)


def dlvl(game: Game) -> int:
    m = re.search(r"(\d+)", game.obs.status_text("dungeon-level") or "")
    return int(m.group(1)) if m else 0


def turn(game: Game) -> int:
    return int(game.obs.status_text("time") or 0)


def resolve(game: Game) -> None:
    """Clear any non-command prompt so the next action can run. Never says yes."""
    for _ in range(30):
        need = game.need
        if need is None:
            return
        if isinstance(need, KeyNeed) and need.kind == "command":
            return
        if isinstance(need, AckNeed):
            game.ack()
        elif isinstance(need, MenuNeed):
            game.select([])
        elif isinstance(need, YnNeed):
            game.press("n")
        else:
            game.cancel()


def ack_all(game: Game) -> None:
    """Dismiss --More-- and text windows until a command prompt appears."""
    resolve(game)


_IGNORE: dict[tuple[int, int], int] = {}  # square -> turn until which we leave it alone
_NOTURN: dict[tuple[int, int], int] = {}  # square -> attack-call count until which we skip it
_CALLS = [0]
FRESH_KILLS: dict[tuple[int, int], int] = {}  # square -> turn we killed something there


def monsters_adjacent(game: Game) -> list[tuple[str, str, tuple[int, int]]]:
    """(direction key, glyph, square) for each adjacent monster we are willing to melee."""
    x, y = hero(game)
    t = turn(game)
    out: list[tuple[str, str, tuple[int, int]]] = []
    for key, (dx, dy) in DIRS.items():
        px, py = x + dx, y + dy
        if not (0 <= px < 80 and 0 <= py < 21):
            continue
        cell = game.obs.cell(px, py)
        c = cell.char
        if c == "F" and cell.color != "brightgreen":
            continue  # molds have passive damage; lichens (bright green) are fine
        if (c in MONSTER_CHARS and c not in NEVER_MELEE and c != "@" and _IGNORE.get((px, py), -1) < t
                and _NOTURN.get((px, py), -1) < _CALLS[0]):
            out.append((key, c, (px, py)))
    return out


COMBAT = re.compile(r"\b(hit|hits|miss|misses|kill|killed|destroy|bite|bites|claw|claws|touch)\b", re.I)


def attack_adjacent(game: Game) -> bool:
    """Melee one adjacent monster. A move with no combat message (a pet swap) is ignored for 10 turns."""
    adj = monsters_adjacent(game)
    if not adj:
        return False
    _CALLS[0] += 1
    key, _, pos = adj[0]
    t0 = turn(game)
    game.press(key)
    msgs = " ".join(m.text for m in game.obs.messages)
    resolve(game)
    if "You kill" in msgs:
        FRESH_KILLS[pos] = turn(game)  # the corpse (if any) lies on that square
    if turn(game) == t0 and not COMBAT.search(msgs):
        # no time passed: a diagonal out of a doorway, or a blocked attack. Try something else for a while.
        _NOTURN[pos] = _CALLS[0] + 8
        return False
    if ("in the way" in msgs or "swap places" in msgs) and not COMBAT.search(msgs):
        _IGNORE[pos] = turn(game) + 12  # the pet moved into our way: do not keep bumping it
    return True


def open_adjacent_door(game: Game) -> bool:
    """Walk into an adjacent closed door (autoopen). Kick it if locked."""
    x, y = hero(game)
    for key, (dx, dy) in DIRS.items():
        if game.obs.cell(x + dx, y + dy).char == "+":
            game.press(key)
            msgs = " ".join(m.text for m in game.obs.messages)
            if "locked" in msgs:
                game.press("^D")
                if isinstance(game.need, KeyNeed) and game.need.kind == "direction":
                    game.press(key)
            resolve(game)
            return True
    return False


BLOCKED: dict[tuple[int, int], int] = {}  # squares a step failed into (invisible monster, ghost) -> call count


def _walkable(game: Game, x: int, y: int) -> bool:
    if BLOCKED.get((x, y), -1) >= _CALLS[0]:
        return False
    cell = game.obs.cell(x, y)
    if cell.char in FLOOR or cell.char == "+":  # a closed door opens when walked into
        return True
    return cell.char in "|-" and cell.color == "brown"  # open door (walls are gray)


def _is_door(game: Game, x: int, y: int) -> bool:
    cell = game.obs.cell(x, y)
    return cell.char == "+" or (cell.char in "|-" and cell.color == "brown")


VISITED: set[tuple[int, int]] = set()  # squares this run has stood on; rock next to corridors is never revealed


def frontier_path(game: Game) -> list[tuple[int, int]] | None:
    """Shortest walkable path from the hero to an unvisited known square touching unexplored space."""
    rows = game.obs.rows()
    start = hero(game)
    VISITED.add(start)
    prev: dict[tuple[int, int], tuple[int, int]] = {}
    seen = {start}
    q: deque[tuple[int, int]] = deque([start])
    goal: tuple[int, int] | None = None
    while q and goal is None:
        x, y = q.popleft()
        if (x, y) not in VISITED and any(
            0 <= x + dx < 80 and 0 <= y + dy < 21 and rows[y + dy][x + dx] == " "
            for dx, dy in DIRS.values()
        ):
            goal = (x, y)
            break
        for dx, dy in DIRS.values():
            nx, ny = x + dx, y + dy
            if not (0 <= nx < 80 and 0 <= ny < 21) or (nx, ny) in seen:
                continue
            if dx != 0 and dy != 0:
                continue  # orthogonal steps only: the hero's own square hides whether it is a doorway
            if _walkable(game, nx, ny):
                seen.add((nx, ny))
                prev[(nx, ny)] = (x, y)
                q.append((nx, ny))
    if goal is None:
        return None
    path = [goal]
    while prev[path[-1]] != start:
        path.append(prev[path[-1]])
    path.reverse()
    return path


def walk(game: Game, path: list[tuple[int, int]], max_steps: int = 10) -> int:
    """Send one direction key per square along path, stopping if the hero is not where expected."""
    n = 0
    for nxt in path[:max_steps]:
        here = hero(game)
        dx, dy = nxt[0] - here[0], nxt[1] - here[1]
        key = next((k for k, v in DIRS.items() if v == (dx, dy)), None)
        if key is None:
            break
        t0 = turn(game)
        game.press(key)
        if "locked" in " ".join(m.text for m in game.obs.messages):
            game.press("^D")  # kick the locked door open
            if isinstance(game.need, KeyNeed) and game.need.kind == "direction":
                game.press(key)
        resolve(game)
        if hero(game) != nxt:
            if turn(game) == t0:
                BLOCKED[nxt] = _CALLS[0] + 30  # nothing happened: something invisible is there
            break
        VISITED.add(nxt)
        n += 1
        if any(game.obs.cell(hero(game)[0] + dx, hero(game)[1] + dy).char in MONSTER_CHARS | set("F")
               for dx, dy in DIRS.values()):
            break  # stop walking when any monster (even an exploding gas spore) is next to us
    return n


def travel(game: Game, x: int, y: int) -> bool:
    """Travel command: '_' then a map position. Returns True if the hero moved."""
    before = hero(game)
    resolve(game)
    game.press("_")
    if isinstance(game.need, PositionNeed):
        game.position(x, y)
    resolve(game)
    return hero(game) != before


STAIRS_SEEN: set[tuple[int, int]] = set()  # the hero's glyph hides stairs it stands on
STATE_FILE = Path(__file__).with_name("state.json")


def find_glyph(game: Game, ch: str) -> tuple[int, int] | None:
    pts = game.obs.find(ch)
    if ch == ">":
        STAIRS_SEEN.update(pts)
    return pts[0] if pts else None


def load_state(turn_now: int) -> dict[str, int]:
    """Persisted per-character facts (last prayer turn). Reset when the turn counter went back (new hero)."""
    try:
        d = json.loads(STATE_FILE.read_text())
    except (OSError, ValueError):
        d = {}
    if d.get("last_pray", -10_000) > turn_now:  # a prayer later than now means a different hero
        d = {}
    return {"turn": turn_now, "last_pray": d.get("last_pray", -10_000)}


def save_state(state: dict[str, int]) -> None:
    STATE_FILE.write_text(json.dumps(state))


def inventory_letter(game: Game, pattern: str) -> str | None:
    """Letter of the first inventory line matching pattern. Closes the window."""
    resolve(game)
    game.press("i")
    text = game.text() if isinstance(game.need, (MenuNeed, AckNeed)) else ""
    resolve(game)
    for line in text.splitlines():
        m = re.match(r"^\s*([a-zA-Z])\s-\s(.*)$", line)
        if m and re.search(pattern, m.group(2), re.I):
            return m.group(1)
    return None


SAFE_CORPSE = re.compile(r"newt|jackal|sewer rat|gecko|grid bug|lichen|goblin|hobbit|gnome|hill orc|kitten|little dog|fox|coyote", re.I)  # never old or unknown corpses


def eat_corpse_here(game: Game) -> bool:
    """Eat the corpse under the hero if it is on the safe list. Answers the 'eat it?' prompt."""
    resolve(game)
    game.press("e")
    if isinstance(game.need, YnNeed) and "corpse" in game.need.prompt:
        if SAFE_CORPSE.search(game.need.prompt):
            game.press("y")
            resolve(game)
            return True
        game.press("n")
    resolve(game)
    return False


def eat_food(game: Game) -> bool:
    letter = inventory_letter(game, r"food ration|lichen|apple|carrot|tripe|meat|egg|corpse|cram|lembas|fortune")
    if letter is None:
        return False
    resolve(game)
    game.press("e")
    if isinstance(game.need, YnNeed):
        game.press(letter)
    resolve(game)
    return True


def pray(game: Game) -> None:
    resolve(game)
    game.press("#")
    if isinstance(game.need, LineNeed):
        game.type("pray")
    if isinstance(game.need, YnNeed):
        game.press("y")
    resolve(game)


def step_toward_stairs_or_explore(game: Game) -> str:
    """One navigation decision: descend if on '>', travel to '>' if seen, else explore."""
    down = find_glyph(game, ">")
    if hero(game) in STAIRS_SEEN:
        resolve(game)
        game.press(">")
        resolve(game)
        return "descend"
    if down is not None and down != hero(game):
        hx, hy = hero(game)
        if max(abs(down[0] - hx), abs(down[1] - hy)) == 1:
            key = next(k for k, v in DIRS.items() if v == (down[0] - hx, down[1] - hy))
            game.press(key)
            resolve(game)
            return "step to stairs"
        if travel(game, down[0], down[1]):
            return "to stairs"
    resolve(game)
    if open_adjacent_door(game):
        return "door"
    path = frontier_path(game)
    if path:
        walk(game, path)
        return "explore"
    for _ in range(5):
        resolve(game)
        game.press("s")
    resolve(game)
    return "search"
