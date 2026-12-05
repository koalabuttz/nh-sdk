"""hk2 helpers. Kept small; each one was added for a problem seen in a run."""

from __future__ import annotations

from nhsdk import AckNeed, Game, KeyNeed, LineNeed, MenuNeed, MenuRow, PositionNeed, YnNeed


def _norm(text: str) -> str:
    t = text.strip().lower()
    for art in ("an ", "a "):
        if t.startswith(art):
            t = t[len(art):]
    return t


def pick_row(game: Game, want: str) -> MenuRow | None:
    """The selectable menu row whose text (articles dropped, case ignored) equals ``want``."""
    w = want.lower()
    for r in game.menu_rows():
        if r.selectable and _norm(r.text) == w:
            return r
    return None


def pick_first(game: Game, prefs: list[str]) -> str | None:
    """Select the first preference that matches a row; return it, or None (selects nothing).

    Never falls back to a default row: the tutorial prompt's first row closes the episode.
    """
    if not isinstance(game.need, MenuNeed):
        return None
    for p in prefs:
        row = pick_row(game, p)
        if row is not None:
            game.select([row])
            return p
    return None


# ---- map helpers (added after run 4: the SDK has no path or explore helper) ----

from collections import deque  # noqa: E402

from nhsdk import Obs  # noqa: E402

# Anything drawn that is not rock or wall is treated as passable: floor, corridor,
# stairs, objects, and monsters (a monster standing in a corridor must not cut the
# path; the square under it is floor). "+" may be a closed door: travel may stop there.
BLOCK = set(" -|")


def _walkable(rows: list[str], x: int, y: int) -> bool:
    """Is the drawn square at (x, y) something the hero can step on?

    Open doors are drawn as '|' in a horizontal wall and '-' in a vertical wall.
    A wall glyph is walkable only when one of its open sides is not wall: a '|'
    with floor above or below, or a '-' with floor left or right.
    """
    c = rows[y][x]
    if c not in BLOCK:
        return True
    if c == "|":
        return any(0 <= y + dy < 21 and rows[y + dy][x] not in BLOCK for dy in (-1, 1))
    if c == "-":
        return any(0 <= x + dx < 80 and rows[y][x + dx] not in BLOCK for dx in (-1, 1))
    return False


def hero_pos(obs: Obs) -> tuple[int, int] | None:
    if obs.cursor is not None:
        return obs.cursor
    hits = obs.find("@")
    return hits[0] if hits else None


def find_char(obs: Obs, ch: str) -> tuple[int, int] | None:
    hits = obs.find(ch)
    return hits[0] if hits else None


def frontier(obs: Obs, done: set[tuple[int, int]] | None = None,
             min_dist: int = 1) -> tuple[int, int] | None:
    """Nearest walkable map cell (by BFS from the hero) that touches an unexplored blank.

    Corridor walls are never drawn, so every corridor square touches blank rock.
    Pass ``done`` (cells already visited as targets) so the search moves on.
    """
    done = done or set()
    start = hero_pos(obs)
    if start is None:
        return None
    rows = obs.rows()
    seen = {start: 0}
    q: deque[tuple[int, int]] = deque([start])
    while q:
        x, y = q.popleft()
        d = seen[(x, y)]
        if (x, y) != start and (x, y) not in done and d >= min_dist:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < 80 and 0 <= ny < 21 and rows[ny][nx] == " ":
                        return (x, y)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                nx, ny = x + dx, y + dy
                if (nx, ny) in seen or not (0 <= nx < 80 and 0 <= ny < 21):
                    continue
                if _walkable(rows, nx, ny):
                    seen[(nx, ny)] = d + 1
                    q.append((nx, ny))
    return None


def travel(game: Game, x: int, y: int) -> None:
    """Travel with the `_` command to a map square.

    Answers the position prompt directly. If the game is left in some other
    prompt afterwards (seen: a "Where do you want to travel to?" menu), cancel
    it so the next pass starts at a command prompt.
    """
    if not isinstance(game.need, KeyNeed):
        game.cancel()
    game.press("_")
    if isinstance(game.need, PositionNeed):
        game.position(x, y)
    while game.need is not None and not isinstance(game.need, (KeyNeed, AckNeed)):
        game.cancel()


DIRS = {(-1, -1): "y", (0, -1): "k", (1, -1): "u", (-1, 0): "h",
        (1, 0): "l", (-1, 1): "b", (0, 1): "j", (1, 1): "n"}


def adjacent_monsters(obs: Obs, pet: str = "f") -> list[tuple[int, int]]:
    """Squares next to the hero that show a monster-like glyph (not the pet, not the hero)."""
    hx, hy = hero_pos(obs) or (-9, -9)
    rows = obs.rows()
    out = []
    for dx, dy in DIRS:
        x, y = hx + dx, hy + dy
        if 0 <= x < 80 and 0 <= y < 21:
            c = rows[y][x]
            if (c.isalpha() or c in ":&'~;") and c != pet and c != "@":
                out.append((x, y))
    return out


def attack_dir(game: Game, hero: tuple[int, int], target: tuple[int, int]) -> None:
    """Fight toward an adjacent square with F + direction (no move if empty)."""
    dx = target[0] - hero[0]
    dy = target[1] - hero[1]
    game.keys(["F", DIRS[(dx, dy)]])


def eat_from_pack(game: Game, letter: str = "o") -> str:
    """Eat the item with inventory ``letter`` (or a corpse here when asked). Returns the last message."""
    if not isinstance(game.need, KeyNeed):
        game.cancel()
    game.press("e")
    for _ in range(4):
        need = game.need
        if isinstance(need, YnNeed):
            if "here" in need.prompt:
                game.press("y")
            else:
                game.press(letter)
        elif isinstance(need, AckNeed):
            game.ack()
        else:
            break
    msgs = [m.text for m in game.obs.messages]
    return msgs[-1] if msgs else ""


def force_bolt(game: Game, target: tuple[int, int], hero: tuple[int, int]) -> bool:
    """Cast force bolt (Z, pick the spell, direction) at an adjacent square. False if it did not start."""
    if not isinstance(game.need, KeyNeed):
        game.cancel()
    game.press("Z")
    need = game.need
    if isinstance(need, MenuNeed):
        spell = [r for r in game.menu_rows() if r.selectable and "force bolt" in r.text]
        if not spell:
            game.cancel()
            return False
        game.select([spell[0]])
    need = game.need
    if isinstance(need, KeyNeed) and need.kind == "direction":
        game.press(DIRS[(target[0] - hero[0], target[1] - hero[1])])
        return True
    game.cancel()
    return False


def _is_door(rows: list[str], x: int, y: int) -> bool:
    """A '+' is a closed door when it has at most one floor square beside it.

    A spellbook lies on floor (usually four floor neighbours); a door sits in a wall.
    """
    floor = 0
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        nx, ny = x + dx, y + dy
        if 0 <= nx < 80 and 0 <= ny < 21 and rows[ny][nx] == ".":
            floor += 1
    return floor <= 1


def adjacent_doors(obs: Obs) -> list[tuple[int, int]]:
    """Squares next to the hero showing a closed door ('+')."""
    hx, hy = hero_pos(obs) or (-9, -9)
    rows = obs.rows()
    out = []
    for dx, dy in DIRS:
        x, y = hx + dx, hy + dy
        if 0 <= x < 80 and 0 <= y < 21 and rows[y][x] == "+" and _is_door(rows, x, y):
            out.append((x, y))
    return out


def open_door(game: Game, hero: tuple[int, int], door: tuple[int, int]) -> str:
    """Open a closed door next to the hero; kick it if it is locked. Returns the last message."""
    d = DIRS[(door[0] - hero[0], door[1] - hero[1])]
    game.keys(["o", d])
    for _ in range(3):
        if isinstance(game.need, YnNeed):
            game.press("n")
        elif isinstance(game.need, AckNeed):
            game.ack()
        else:
            break
    msgs = [m.text for m in game.obs.messages]
    last = msgs[-1] if msgs else ""
    if "locked" in last:
        game.keys(["^D", d])
    return last


def pray(game: Game) -> None:
    """#pray, answer yes, and acknowledge the messages. Only when prayer is safe (see the lab log)."""
    if not isinstance(game.need, KeyNeed):
        game.cancel()
    game.press("#")
    if isinstance(game.need, LineNeed):
        game.type("pray")
    for _ in range(8):
        need = game.need
        if isinstance(need, YnNeed):
            game.press("y")
        elif isinstance(need, AckNeed):
            game.ack()
        else:
            break


def pick_up_here(game: Game) -> str:
    """Press ',' on the current square, answer a pick-up menu with its first row."""
    if not isinstance(game.need, KeyNeed):
        game.cancel()
    game.press(",")
    for _ in range(4):
        need = game.need
        if isinstance(need, MenuNeed):
            rows = [r for r in game.menu_rows() if r.selectable]
            if not rows:
                game.cancel()
                break
            game.select(rows[:1])
        elif isinstance(need, YnNeed):
            game.press("n")
        elif isinstance(need, AckNeed):
            game.ack()
        else:
            break
    msgs = [m.text for m in game.obs.messages]
    return msgs[-1] if msgs else ""
