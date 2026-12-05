"""hk1 helpers: monsters, prayer, travel, frontier exploration, descend."""
from __future__ import annotations

from nhsdk import Game, YnNeed, MenuNeed, AckNeed, PositionNeed, LineNeed, GameOver, Obs

TERRAIN = set(".#<>{_^|-+ ")  # what is never a monster
ITEMS = set("%)[!?=/\"(*$`0,")
DIRS = {(-1, -1): "y", (0, -1): "k", (1, -1): "u", (-1, 0): "h",
        (1, 0): "l", (-1, 1): "b", (0, 1): "j", (1, 1): "n"}


def find_char(game: Game, ch: str) -> list[tuple[int, int]]:
    return list(game.obs.find(ch))


def me(game: Game) -> tuple[int, int]:
    return find_char(game, "@")[0]


def cell(game: Game, x: int, y: int) -> str:
    rows = game.obs.rows()
    if 0 <= y < len(rows) and 0 <= x < len(rows[y]):
        return rows[y][x]
    return " "


def stat(o: Obs, name: str) -> int:
    try:
        return int(o.status_text(name) or 0)
    except ValueError:
        return 0


def hp(game: Game) -> int:
    return stat(game.obs, "hitpoints")


def hp_max(game: Game) -> int:
    return max(stat(game.obs, "hitpoints-max"), 1)


def turn(game: Game) -> int:
    return stat(game.obs, "time")


def settle(game: Game, limit: int = 25) -> None:
    """Dismiss --More-- acks. Unwanted yes/no -> no. Menus and positions -> cancel."""
    for _ in range(limit):
        n = game.need
        if n is None:
            return
        if isinstance(n, AckNeed):
            game.ack()
        elif isinstance(n, YnNeed):
            game.press("n")
        elif isinstance(n, (MenuNeed, PositionNeed, LineNeed)):
            game.cancel()
        else:
            return


NEVER_MELEE = set("e")  # floating eye: melee paralyses you


def adjacent_monsters(game: Game) -> list[tuple[int, int, str]]:
    x, y = me(game)
    out: list[tuple[int, int, str]] = []
    for (dx, dy) in DIRS:
        c = cell(game, x + dx, y + dy)
        if c not in TERRAIN and c not in ITEMS and c != "@":
            out.append((dx, dy, c))
    return out


def fightable(game: Game) -> list[tuple[int, int, str]]:
    return [m for m in adjacent_monsters(game) if m[2] not in NEVER_MELEE]


def fight_adjacent(game: Game) -> int:
    """Attack each adjacent monster with F+dir. Returns attacks sent."""
    n = 0
    for dx, dy, _c in fightable(game):
        if game.need is None:
            break
        game.press("F")
        game.press(DIRS[(dx, dy)])
        settle(game)
        n += 1
    return n


def pray(game: Game) -> bool:
    """#pray, confirm, and dismiss messages. Only use when HP is low."""
    game.press("#")
    if game.need is None:
        return False
    game.type("pray")
    n = game.need
    if isinstance(n, YnNeed):
        game.press("y")
    settle(game, 10)
    return True


def travel(game: Game, x: int, y: int) -> None:
    settle(game)
    if game.need is None:
        return
    game.press("_")
    if isinstance(game.need, PositionNeed):
        game.position(x, y)
    settle(game)


def is_door(game: Game, x: int, y: int) -> bool:
    return cell(game, x, y) in "+" and game.obs.cell(x, y).color == "brown"


def frontier(game: Game) -> list[tuple[int, int]]:
    """Walkable squares next to unexplored blank space, plus closed doors."""
    rows = game.obs.rows()
    out: list[tuple[int, int]] = []
    for y in range(len(rows)):
        for x in range(len(rows[y])):
            c = rows[y][x]
            walk = c in ".#<>{_^" or (c in "|-" and game.obs.cell(x, y).color == "brown")
            if walk:
                if any(cell(game, x + dx, y + dy) == " " for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                    out.append((x, y))
            elif is_door(game, x, y):
                out.append((x, y))
    return out


def rest(game: Game, turns: int = 20) -> None:
    game.keys(str(turns) + "s")
    settle(game)


HUNGER_BAD = ("Hungry", "Weak", "Fainting", "Fainted")


def hunger_text(game: Game) -> str:
    h = game.obs.status.get("hunger")
    return h.text.strip() if h is not None else ""


def hungry(game: Game) -> bool:
    return hunger_text(game) in HUNGER_BAD


def eat_food(game: Game) -> bool:
    """Eat from the pack (first food letter offered), or a corpse on this square.

    Sends e; the prompt "What do you want to eat? [d or ?*]" names the letters.
    """
    game.press("e")
    n = game.need
    prompt = str(getattr(n, "prompt", "") or "")
    if isinstance(n, YnNeed) and "here" in prompt:
        game.press("y")
        settle(game, 10)
        return True
    if isinstance(n, YnNeed) and "eat" in prompt and "[" in prompt:
        inside = prompt[prompt.index("[") + 1:prompt.index("]")]
        letters = [c for c in inside.split(" ")[0] if c.isalpha()]
        if letters:
            game.press(letters[0])
            settle(game, 10)
            return True
    game.cancel()
    settle(game)
    return False
