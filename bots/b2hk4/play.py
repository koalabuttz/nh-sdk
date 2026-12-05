"""hk4: explore, fight, descend. Run: nhsdk run hk4 bots/hk4/play.py

One task per run: walk the level, fight what is adjacent, take '>' when seen.
Stops after MAX_STEPS moves or when HP is low (it does not pray or rest).
"""

from collections import deque
from typing import Deque, Dict, List, Optional, Set, Tuple

from nhsdk import AckNeed, Game, GameOver, KeyNeed, LineNeed, MenuNeed, YnNeed
from nhsdk.game import InvalidAction

MAX_STEPS = 300
LOW_HP_FRACTION = 0.35
MAX_DLVL = 99
FOOD_WORDS = ("food ration", "apple", "carrot", "lichen", "tripe", "egg", "fortune cookie", "cram", "lembas", "candy bar", "pancake", "meat", "corpse")

# dx, dy -> vi key
DIRS: Dict[Tuple[int, int], str] = {
    (-1, 0): "h", (0, 1): "j", (0, -1): "k", (1, 0): "l",
    (-1, -1): "y", (1, -1): "u", (-1, 1): "b", (1, 1): "n",
}
# terrain a hero can walk onto (doors handled separately)
FLOOR = set(".#<>{}_\"^$%)[?!/=*(:&;,")
TERRAIN_WALL = set("|-")
MONSTER_CHARS = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ&@:;")


def settle(game: Game) -> None:
    """Clear any --More--, text window, or odd prompt so a command is awaited."""
    for _ in range(20):
        need = game.need
        if need is None or isinstance(need, KeyNeed):
            return
        if isinstance(need, AckNeed):
            game.ack()
        elif isinstance(need, YnNeed):
            if "Really attack" in need.prompt:
                game.press("n")
            else:
                game.cancel()
        elif isinstance(need, MenuNeed):
            game.cancel()
        else:
            game.cancel()
    print("settle: could not clear prompt", game.need)


def hero(game: Game) -> Optional[Tuple[int, int]]:
    # the cursor sits on the hero; other '@' on the map are shopkeepers, watchmen, etc.
    if game.obs.cursor is not None:
        return game.obs.cursor
    spots = game.obs.find("@")
    return spots[0] if spots else None


def is_monster(ch: str) -> bool:
    return ch in MONSTER_CHARS


def passable(ch: str) -> bool:
    return ch in FLOOR or ch == "+" or is_monster(ch) or ch == " " and False


EXTRA_PASS: Set[Tuple[int, int]] = set()
BLOCKED: Set[Tuple[int, int]] = set()
NOT_MONSTER: Set[Tuple[int, int]] = set()
IGNORE: Set[Tuple[int, int]] = set()


def refresh_doors(game: Game) -> None:
    """Open doors draw as brown | or -, same glyphs as walls: find them by colour."""
    EXTRA_PASS.clear()
    for y, row in enumerate(game.obs.cells):
        for x, c in enumerate(row):
            if c.char in "|-" and c.color == "brown":
                EXTRA_PASS.add((x, y))
            if c.char == "`":
                EXTRA_PASS.add((x, y))


def bfs(
    rows: List[str], start: Tuple[int, int], goal: Set[Tuple[int, int]]
) -> Optional[List[Tuple[int, int]]]:
    """Shortest path over known passable squares. Returns list of steps (dx, dy)."""
    prev: Dict[Tuple[int, int], Optional[Tuple[int, int]]] = {start: None}
    q: Deque[Tuple[int, int]] = deque([start])
    while q:
        cur = q.popleft()
        if cur in goal and cur != start:
            steps: List[Tuple[int, int]] = []
            node: Optional[Tuple[int, int]] = cur
            while node is not None and prev[node] is not None:
                p = prev[node]
                assert p is not None
                steps.append((node[0] - p[0], node[1] - p[1]))
                node = p
            steps.reverse()
            return steps
        x, y = cur
        for (dx, dy) in DIRS:
            nx, ny = x + dx, y + dy
            if not (0 <= nx < 80 and 0 <= ny < 21):
                continue
            if (nx, ny) in prev:
                continue
            ch = rows[ny][nx]
            if (nx, ny) in BLOCKED:
                continue
            if (nx, ny) in NOT_MONSTER and not (ch in FLOOR or ch == "+"):
                ch = "."  # walked here before: a statue, not a monster
            ok = (ch in FLOOR or ch == "+" or is_monster(ch) or (nx, ny) in goal
                  or (nx, ny) in EXTRA_PASS)
            if not ok:
                continue
            # no diagonal moves into or out of door squares
            is_door = ch == "+" or (nx, ny) in EXTRA_PASS or rows[y][x] == "+" or (x, y) in EXTRA_PASS
            if (dx != 0 and dy != 0) and is_door:
                continue
            prev[(nx, ny)] = cur
            q.append((nx, ny))
    return None


def frontier(rows: List[str]) -> Set[Tuple[int, int]]:
    out: Set[Tuple[int, int]] = set()
    for y in range(21):
        for x in range(80):
            if rows[y][x] not in FLOOR and rows[y][x] != "+" and (x, y) not in EXTRA_PASS:
                continue
            for dx, dy in DIRS:
                nx, ny = x + dx, y + dy
                if 0 <= nx < 80 and 0 <= ny < 21 and rows[ny][nx] == " ":
                    out.add((x, y))
                    break
    return out


def adjacent_monsters(game: Game, me: Tuple[int, int]) -> List[Tuple[int, int]]:
    rows = game.obs.rows()
    x0, y0 = me
    found: List[Tuple[int, int]] = []
    for (dx, dy) in DIRS:
        x, y = x0 + dx, y0 + dy
        if 0 <= x < 80 and 0 <= y < 21 and is_monster(rows[y][x]) and (x, y) not in NOT_MONSTER \
                and (x, y) not in IGNORE:
            found.append((dx, dy))
    return found


TRACE = False


def move(game: Game, dx: int, dy: int) -> None:
    if TRACE:
        print("move", DIRS[(dx, dy)], hero(game))
    game.press(DIRS[(dx, dy)])
    settle(game)


def hunger_text(game: Game) -> str:
    # conditions and hunger both show on the bottom status line
    h = game.obs.status_text("hunger")
    if h:
        return h.strip()
    for c in game.obs.conditions:
        if c.text.strip() in ("Hungry", "Weak", "Faint"):
            return c.text.strip()
    return ""


def eat(game: Game) -> bool:
    """Eat the first food letter the prompt offers. False if none."""
    game.press("e")
    need = game.need
    if not isinstance(need, YnNeed):
        game.cancel()
        settle(game)
        return False
    inside = need.prompt[need.prompt.find("[") + 1:]
    letters = [c for c in inside if c.isalpha()]
    if not letters:
        game.cancel()
        settle(game)
        return False
    print("eating", letters[0], "from prompt:", need.prompt)
    game.press(letters[0])
    settle(game)
    return True


def turn_now(game: Game) -> int:
    return int(game.obs.status_text("time") or "0")


def pray(game: Game) -> None:
    game.press("#")
    if isinstance(game.need, LineNeed):
        game.type("pray")
    for _ in range(12):
        need = game.need
        if need is None or isinstance(need, KeyNeed):
            break
        if isinstance(need, YnNeed) and "pray" in need.prompt.lower():
            game.press("y")
        elif isinstance(need, AckNeed):
            game.ack()
        else:
            game.cancel()
    settle(game)
    print("prayed at turn", turn_now(game), "hp", game.obs.status_text("hitpoints"))


def low_hp(game: Game) -> bool:
    hp = game.obs.status_text("hitpoints")
    mx = game.obs.status_text("hitpoints-max")
    if hp is None or mx is None:
        return False
    return int(hp) < LOW_HP_FRACTION * int(mx)


def fr_ready(rows: List[str], me: Tuple[int, int], visited: Set[Tuple[int, int]]) -> bool:
    return bool(frontier(rows) - visited)


def main(game: Game) -> None:
    settle(game)
    steps = 0
    known_down: Set[Tuple[int, int]] = set()
    visited: Set[Tuple[int, int]] = set()
    last_pray = -1000
    searches = 0
    attacks: Dict[Tuple[int, int], int] = {}
    eat_tries = 0
    start_dlvl = game.obs.status_text("dungeon-level")
    print("start:", start_dlvl, "hp", game.obs.status_text("hitpoints"))
    try:
        while steps < MAX_STEPS:
            settle(game)
            me = hero(game)
            if me is None:
                print("no hero on screen")
                break
            if hunger_text(game) in ("Hungry", "Weak", "Faint") and eat_tries < 3:
                eat_tries += 1
                if not eat(game):
                    print("no food to eat, hunger", hunger_text(game))
                    if hunger_text(game) in ("Weak", "Faint") and turn_now(game) - last_pray >= 1000:
                        pray(game)
                        last_pray = turn_now(game)
                continue
            if hunger_text(game) == "":
                eat_tries = 0
            if low_hp(game):
                hp = int(game.obs.status_text("hitpoints") or "0")
                mx = int(game.obs.status_text("hitpoints-max") or "1")
                if (hp < mx // 7 or hp < 6) and turn_now(game) >= 150 and turn_now(game) - last_pray >= 1000:
                    pray(game)
                    last_pray = turn_now(game)
                    steps += 1
                    continue
                print("low hp, resting. hp", hp, "/", mx)
                for _ in range(10):
                    game.press("s")
                    settle(game)
                    steps += 1
                continue
            refresh_doors(game)
            rows = game.obs.rows()
            foes = adjacent_monsters(game, me)
            if foes:
                dx, dy = foes[0]
                tgt = (me[0] + dx, me[1] + dy)
                attacks[tgt] = attacks.get(tgt, 0) + 1
                if attacks[tgt] > 12:
                    # swung 12 times and it never died: a shopkeeper or peaceful, not a fight
                    print("ignoring peaceful at", tgt)
                    IGNORE.add(tgt)
                    BLOCKED.add(tgt)
                    attacks[tgt] = 0
                    continue
                move(game, dx, dy)
                if hero(game) == tgt:
                    # it was not a monster (statue, remembered glyph): we walked onto it
                    NOT_MONSTER.add(tgt)
                steps += 1
                continue
            known_down |= set((x, y) for y, row in enumerate(rows) for x, c in enumerate(row) if c == ">")
            down = set(known_down)
            xl = int(game.obs.status_text("experience-level") or "1")
            dlvl = int(((game.obs.status_text("dungeon-level") or "Dlvl:1").split(":")[-1]).strip() or "1")
            may_descend = xl >= (dlvl + 1) // 2
            if down and not may_descend and not fr_ready(rows, me, visited):
                print("gated: XL", xl, "Dlvl", dlvl, "- not descending yet")
                break
            if down and may_descend:
                if me in down:
                    game.press(">")
                    settle(game)
                    print("descended; now", game.obs.status_text("dungeon-level"))
                    known_down.clear()
                    steps += 1
                    continue
                path = bfs(rows, me, down)
                if path:
                    dx, dy = path[0]
                    move(game, dx, dy)
                    steps += 1
                    continue
            visited.add(me)
            fr = frontier(rows) - visited - BLOCKED
            path = bfs(rows, me, fr) if fr else None
            if not path:
                if searches >= 6:
                    print("nothing left to explore; searched", searches, "times")
                    break
                searches += 1
                print("dead end: searching round", searches)
                for _ in range(10):
                    game.press("s")
                    settle(game)
                    steps += 1
                visited.clear()
                visited.add(me)
                BLOCKED.clear()
                continue
            dx, dy = path[0]
            nxt = (me[0] + dx, me[1] + dy)
            move(game, dx, dy)
            after = hero(game)
            if any("You see here" in m.text for m in game.obs.messages) and any(
                    w in " ".join(m.text for m in game.obs.messages) for w in FOOD_WORDS):
                print("food here:", [m.text for m in game.obs.messages][-1:])
                game.press(",")
                settle(game)
                eat_tries = 0
            if after == me:
                # the game refused the step silently (diagonal through a door, rock, ...)
                BLOCKED.add(nxt)
                if TRACE:
                    print("blocked", nxt)
            if rows[nxt[1]][nxt[0]] == "+" and any("locked" in m.text for m in game.obs.messages):
                print("locked door at", nxt, "- kicking")
                game.press("^D")
                if isinstance(game.need, KeyNeed):
                    game.press(DIRS[(dx, dy)])
                settle(game)
            steps += 1
    except GameOver:
        print("GAME OVER")
        return
    except InvalidAction as e:
        print("refused:", e.code, e.action)
    print("end: dlvl", game.obs.status_text("dungeon-level"),
          "hp", game.obs.status_text("hitpoints"), "/", game.obs.status_text("hitpoints-max"),
          "turn", game.obs.status_text("time"), "steps", steps)
    print(game.screen())
