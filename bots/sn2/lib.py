from nhsdk import Game


def pick(game: Game, key: str) -> None:
    """Select the menu row whose item letter is key."""
    for r in game.menu_rows():
        if r.key == ord(key) and r.selectable:
            game.select([r])
            return
    raise ValueError("no row " + key)


def show(game: Game, full: bool = False) -> None:
    """Print screen with empty map rows dropped."""
    n = game.need
    if n is not None and n.kind in ("menu", "ack"):
        print(game.text())
    lines = game.screen().split("\n")
    print("\n".join(l for l in lines if l.strip()))


from collections import deque
from nhsdk import GameOver

WALK = set(".#<>{_^$)[(%*!?/=\"+`0&")
DIRS = {"h": (-1, 0), "l": (1, 0), "k": (0, -1), "j": (0, 1),
        "y": (-1, -1), "u": (1, -1), "b": (-1, 1), "n": (1, 1)}


def hero(game: Game) -> tuple[int, int]:
    c = game.obs.cursor
    return (c[0], c[1]) if c else (0, 0)


def hp(game: Game) -> tuple[int, int]:
    return int(game.obs.status_text("hitpoints") or 0), int(game.obs.status_text("hitpoints-max") or 1)


def walkable(game: Game, x: int, y: int) -> bool:
    if not (0 <= x < 80 and 0 <= y < 21):
        return False
    c = game.obs.cell(x, y)
    if c.char in "|-" and c.color in ("brown", "orange", "yellow"):
        return True  # open door
    return c.char in WALK or c.char.isalpha() or c.char == "@"


def frontier(game: Game) -> list[tuple[int, int]]:
    """Walkable known cells reachable from hero, ordered by BFS distance, that touch unknown space."""
    start = hero(game)
    seen = {start}
    dq = deque([start])
    out: list[tuple[int, int]] = []
    while dq:
        x, y = dq.popleft()
        unknown = False
        for dx, dy in DIRS.values():
            nx, ny = x + dx, y + dy
            if 0 <= nx < 80 and 0 <= ny < 21 and game.obs.cell(nx, ny).char == " ":
                unknown = True
        if unknown and (x, y) != start:
            out.append((x, y))
        for dx, dy in DIRS.values():
            nx, ny = x + dx, y + dy
            if (nx, ny) not in seen and walkable(game, nx, ny):
                # no diagonal through doors is ignored; travel handles pathing
                seen.add((nx, ny))
                dq.append((nx, ny))
    return out


def kind(game: Game) -> str:
    n = game.need
    return "closed" if n is None else n.kind


def travel(game: Game, x: int, y: int) -> None:
    """Travel with _ to map square (x, y)."""
    game.press("_")
    while kind(game) in ("ack", "menu"):
        if kind(game) == "ack":
            game.ack()
        else:
            game.select([])
    if kind(game) == "position":
        game.position(x, y)
    elif kind(game) == "yn":
        game.press("y")
    while kind(game) == "ack":
        game.ack()


def clear(game: Game) -> None:
    """Dismiss any ack/menu/prompt back to command."""
    for _ in range(10):
        n = game.need
        if n is None or n.kind == "command":
            return
        if n.kind == "ack":
            game.ack()
        else:
            game.cancel()


def monsters(game: Game, pet: str) -> list[tuple[int, int, str]]:
    """Visible monster-like letters (excluding pet char and hero)."""
    out = []
    hx, hy = hero(game)
    for y in range(21):
        for x in range(80):
            c = game.obs.cell(x, y)
            if (c.char.isalpha() or c.char in ":;") and c.char != pet and (x, y) != (hx, hy):
                out.append((x, y, c.char))
            elif c.char in "@&" and (x, y) != (hx, hy):
                out.append((x, y, c.char))
    return out


def dirkey(dx: int, dy: int) -> str | None:
    for k, v in DIRS.items():
        if v == (dx, dy):
            return k
    return None


def fight_adjacent(game: Game, pet: str) -> bool:
    """Attack an adjacent hostile with force bolt (Z a dir) if power>=5 else melee. True if acted."""
    hx, hy = hero(game)
    for x, y, ch in monsters(game, pet):
        k = dirkey(x - hx, y - hy)
        if k is not None:
            pw = int(game.obs.status_text("power") or 0)
            if pw >= 5:
                game.press("Z")
                clear_menu_cast(game)
                game.press(k)
            else:
                game.keys("F" + k)
            clear(game)
            return True
    return False


def clear_menu_cast(game: Game) -> None:
    if kind(game) == "menu":
        pick(game, "a")


def dlvl(game: Game) -> int:
    import re
    m = re.search(r"\d+", game.obs.status_text("dungeon-level") or "")
    return int(m.group()) if m else 0


def pray(game: Game) -> None:
    game.press("#")
    game.type("pray")
    game.press("y")
    for _ in range(10):
        if kind(game) == "ack":
            game.ack()
    clear(game)


def hunger(game: Game) -> str:
    return game.obs.status_text("hunger") or ""
