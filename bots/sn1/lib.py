"""sn1 helpers."""
from __future__ import annotations
from nhsdk import Game, MenuNeed, AckNeed, GameOver, InvalidAction


def show(game: Game) -> None:
    """Compact screen: drops blank map rows; shows menu/text if one is open."""
    try:
        lines = game.screen().split("\n")
        print("\n".join(l for l in lines if l.strip()))
        if isinstance(game.need, (MenuNeed, AckNeed)):
            print("---\n" + game.text())
    except GameOver:
        print("[game over]")


def drive(game: Game, spec: str) -> None:
    """Run a key spec. Tokens: plain chars pressed one by one; {text} types a line;
    <ack> acks; <sel:a,b> selects menu rows by item letter; <esc>."""
    i = 0
    while i < len(spec):
        c = spec[i]
        try:
            if c == "{":
                j = spec.index("}", i)
                game.type(spec[i + 1:j]); i = j + 1; continue
            if c == "<":
                j = spec.index(">", i)
                t = spec[i + 1:j]; i = j + 1
                if t == "ack": game.ack()
                elif t == "esc": game.cancel()
                elif t.startswith("sel:"):
                    letters = [x for x in t[4:].split(",") if x]
                    rows = [r for r in game.menu_rows() if r.key is not None and chr(r.key) in letters]
                    game.select(rows)
                continue
            
            if c == "^":
                game.press(spec[i:i+2]); i += 2; continue
            game.press(c); i += 1
        except InvalidAction as e:
            print("INVALID", e.code, "at", spec[i:]); return
        except GameOver:
            print("[game over]"); return


# ---------------------------------------------------------------- exploration
from collections import deque
from nhsdk import YnNeed, KeyNeed, PositionNeed, LineNeed

PASS = set(".#<>{_^'+") | set("$[)(%?!/=\"*`0")  # walkable-ish glyphs
DIRS = [(-1, -1), (0, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (0, 1), (1, 1)]
KEYOF = {(-1, 0): "h", (1, 0): "l", (0, -1): "k", (0, 1): "j",
         (-1, -1): "y", (1, -1): "u", (-1, 1): "b", (1, 1): "n"}


def hero(game: Game) -> tuple[int, int]:
    c = game.obs.cursor
    if c is None:
        pos = game.obs.find("@")
        return pos[0]
    return c


def hp(game: Game) -> tuple[int, int]:
    return int(game.obs.status_text("hitpoints") or 0), int(game.obs.status_text("hitpoints-max") or 1)


def clear_prompts(game: Game) -> None:
    """Dismiss --More-- / text so a command prompt is reached."""
    for _ in range(20):
        n = game.need
        if isinstance(n, AckNeed):
            game.ack()
        elif isinstance(n, KeyNeed) and n.kind == "command":
            return
        elif n is None:
            return
        else:
            game.cancel()


def monsters(game: Game) -> list[tuple[int, int, str]]:
    out = []
    hx, hy = hero(game)
    for y, row in enumerate(game.obs.rows()):
        for x, ch in enumerate(row):
            if (x, y) != (hx, hy) and ((ch.isalpha() and (ch != "F" or game.obs.cell(x, y).color == "brightgreen")) or ch in "&';:"):
                out.append((x, y, ch))
    return out


def adjacent_monster(game: Game) -> tuple[int, int] | None:
    hx, hy = hero(game)
    for x, y, ch in monsters(game):
        if max(abs(x - hx), abs(y - hy)) == 1:
            return (x - hx, y - hy)
    return None


def bfs(game: Game, goal_fn) -> tuple[int, int] | None:  # type: ignore[no-untyped-def]
    rows = game.obs.rows()
    h = hero(game)
    seen = {h}
    q = deque([h])
    while q:
        x, y = q.popleft()
        if (x, y) != h and goal_fn(x, y, rows):
            return (x, y)
        for dx, dy in DIRS:
            nx, ny = x + dx, y + dy
            if (nx, ny) in seen or not (0 <= nx < 80 and 0 <= ny < 21):
                continue
            ch = rows[ny][nx]
            if ch in "-|" and game.obs.cell(nx, ny).color in ("brown", "yellow", "orange"):
                ch = "'"
            if ch in PASS or ch.isalpha() or ch == "@":
                seen.add((nx, ny))
                q.append((nx, ny))
    return None


def travel(game: Game, x: int, y: int) -> None:
    game.press("_")
    n = game.need
    if isinstance(n, PositionNeed):
        game.position(x, y)
    clear_prompts(game)


VISITED: set[tuple[int, int, int]] = set()


def dlvl(game: Game) -> int:
    t = game.obs.status_text("dungeon-level") or "1"
    return int("".join(c for c in t if c.isdigit()) or 1)


def frontier(x: int, y: int, rows: list[str]) -> bool:
    if rows[y][x] in "-|":
        rows[y] = rows[y][:x] + "'" + rows[y][x+1:]
    if rows[y][x] not in ".#'+%[)(*?!/=\"" or (x, y, CUR[0]) in VISITED:
        return False
    for dx, dy in DIRS:
        nx, ny = x + dx, y + dy
        if 0 <= nx < 80 and 0 <= ny < 21 and rows[ny][nx] == " ":
            return True
    return False


CUR = [1]
SEARCHES = [0]
BADSTAIRS: set[tuple[int, int, int]] = set()
NOFOOD = [-999]
DOORTRY: dict[tuple[int, int, int], int] = {}


def hunger(game: Game) -> str:
    return game.obs.status_text("hunger") or ""


def feed(game: Game) -> str:
    """Eat when Hungry, pray when Weak. Returns what was done."""
    h = hunger(game)
    if "Weak" in h or "Faint" in h:
        game.press("#"); game.type("pray")
        for _ in range(6):
            n = game.need
            if isinstance(n, YnNeed): game.press("y")
            elif isinstance(n, AckNeed): game.ack()
            else: break
        clear_prompts(game)
        return "prayed"
    if "Hungry" in h:
        t = int(game.obs.status_text("time") or 0)
        if t < NOFOOD[0] + 300:
            return ""
        NOFOOD[0] = t
        game.press("e")
        n = game.need
        if isinstance(n, YnNeed):
            import re
            m = re.search(r"\[([a-zA-Z])[ ,\]]", n.prompt)
            if m:
                game.press(m.group(1))
                clear_prompts(game)
                return "ate"
            game.cancel()
        clear_prompts(game)
        return "ate" if hunger(game) == "" else "nofood"
    return ""


def explore_step(game: Game) -> str:
    """One planning step. Returns a short status string."""
    clear_prompts(game)
    CUR[0] = dlvl(game)
    f0 = feed(game)
    if f0:
        return f0
    VISITED.add((*hero(game), CUR[0]))
    m = adjacent_monster(game)
    if m is not None:
        game.press(KEYOF[m])
        clear_prompts(game)
        return "fight"
    rows = game.obs.rows()
    st = bfs(game, lambda x, y, r: r[y][x] == ">" and (x, y, CUR[0]) not in BADSTAIRS)
    if st is not None:
        travel(game, *st)
        if hero(game) == st:
            game.press(">")
            clear_prompts(game)
            if dlvl(game) >= 3 and in_mines(game):
                game.press("<"); clear_prompts(game)
                BADSTAIRS.add((*st, CUR[0]))
                return "mines-back"
            return "descended"
        return "to>"
    f = bfs(game, frontier)
    if f is None:
        SEARCHES[0] += 1
        if SEARCHES[0] > 12:
            return "stuck"
        game.keys("s" * 8)
        return "search"
    SEARCHES[0] = 0
    before = hero(game)
    hx, hy = hero(game)
    for (dx, dy) in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        if rows[hy + dy][hx + dx] == "+" and DOORTRY.get((hx + dx, hy + dy, CUR[0]), 0) < 40:
            k = (hx + dx, hy + dy, CUR[0])
            DOORTRY[k] = DOORTRY.get(k, 0) + 1
            game.press(KEYOF[(dx, dy)])
            txt = " ".join(m.text for m in game.obs.messages)
            clear_prompts(game)
            if "locked" in txt or "stuck" in txt or DOORTRY[k] > 1:
                game.press("^D"); game.press(KEYOF[(dx, dy)]); clear_prompts(game)
            return "door"
    travel(game, *f)
    VISITED.add((*hero(game), CUR[0]))
    if hero(game) == before:
        VISITED.add((*f, CUR[0]))
    if hero(game) == before:
        import random
        game.press(random.choice("hjklyubn")); clear_prompts(game)
        return "stuck"
    return "explore"


def pray(game: Game) -> None:
    game.press("#"); game.type("pray")
    for _ in range(8):
        n = game.need
        if isinstance(n, YnNeed): game.press("y")
        elif isinstance(n, AckNeed): game.ack()
        else: break
    clear_prompts(game)


def fight(game: Game, rounds: int = 30) -> None:
    """Attack adjacent monsters, pray at HP<1/7 (once), else wait for them."""
    prayed = False
    for _ in range(rounds):
        clear_prompts(game)
        if game.need is None: return
        lo, mx = hp(game)
        if lo * 7 < mx and not prayed:
            pray(game); prayed = True; continue
        m = adjacent_monster(game)
        if m is None:
            if not monsters(game): return
            game.press("s")
        else:
            game.press(KEYOF[m])


def overview(game: Game) -> str:
    game.press("#"); game.type("overview")
    txt = game.text() if isinstance(game.need, AckNeed) else ""
    clear_prompts(game)
    return txt


def in_mines(game: Game) -> bool:
    txt = overview(game)
    hdr = ""
    for line in txt.split("\n"):
        if line and not line.startswith(" "):
            hdr = line
        if "you are here" in line:
            return "Mines" in hdr
    return False
