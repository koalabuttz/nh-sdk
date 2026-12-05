from collections import deque
from nhsdk import Game, KeyNeed, YnNeed, AckNeed, MenuNeed, GameOver, InvalidAction, PositionNeed

PASS = set(".#<>^$([)%*!?/=\"+_{0")
DIRS = {"h": (-1, 0), "l": (1, 0), "k": (0, -1), "j": (0, 1)}
D8 = {"h": (-1, 0), "l": (1, 0), "k": (0, -1), "j": (0, 1), "y": (-1, -1), "u": (1, -1), "b": (-1, 1), "n": (1, 1)}
STEPS = 900


def clear(game: Game) -> None:
    for _ in range(10):
        n = game.need
        if isinstance(n, AckNeed):
            game.ack()
        elif isinstance(n, YnNeed):
            game.press("n") if "n" in (n.choices or "n") else game.cancel()
        elif isinstance(n, KeyNeed) and n.kind == "command":
            return
        else:
            game.cancel()


def hero(game: Game) -> tuple[int, int] | None:
    p = game.obs.find("@")
    return p[0] if p else None


def hp(game: Game) -> tuple[int, int]:
    return int(game.obs.status_text("hitpoints") or 1), int(game.obs.status_text("hitpoints-max") or 1)


BLOCK: set[tuple[int, int]] = set()
TRIED: set[tuple[int, int, str]] = set()


def plan(game: Game, goal_stairs: bool) -> str | None:
    rows = game.obs.rows()
    h = hero(game)
    if h is None:
        return None
    seen = {h: ""}
    q = deque([h])
    while q:
        c = q.popleft()
        ch = rows[c[1]][c[0]]
        if not goal_stairs:
            for k, (dx, dy) in DIRS.items():
                x, y = c[0] + dx, c[1] + dy
                if 0 <= y < len(rows) and 0 <= x < 80 and rows[y][x] == " " and (c[0], c[1], k) not in TRIED:
                    if c == h:
                        TRIED.add((c[0], c[1], k))
                        return k
                    return seen[c][0]
        for k, (dx, dy) in DIRS.items():
            x, y = c[0] + dx, c[1] + dy
            if not (0 <= y < len(rows) and 0 <= x < 80) or (x, y) in seen:
                continue
            t = rows[y][x]
            if (t in PASS or t.isalpha() or t == ':' or (t in '|-' and game.obs.cell(x, y).color == 'brown')) and (x, y) not in BLOCK:
                seen[(x, y)] = seen[c] + k
                q.append((x, y))
    return None


def descend(game: Game) -> bool:
    d0 = game.obs.status_text("dungeon-level")
    for _ in range(6):
        game.press("_")
        if isinstance(game.need, MenuNeed):
            game.select([])
        if not isinstance(game.need, PositionNeed):
            clear(game); return False
        game.press(">")
        game.press(".")
        clear(game)
        if adjacent_monster(game):
            return False
        game.press(">")
        clear(game)
        if game.obs.status_text("dungeon-level") != d0:
            print("descended to", game.obs.status_text("dungeon-level"))
            return True
    return False


SEARCHED: dict[tuple[int, int], int] = {}


def plan_search(game: Game) -> str | None:
    """Path to nearest corridor dead end searched < 3 times; '' if already there."""
    rows = game.obs.rows()
    h = hero(game)
    if h is None:
        return None
    seen = {h: ""}
    q = deque([h])
    while q:
        c = q.popleft()
        n = 0
        for dx, dy in DIRS.values():
            x, y = c[0] + dx, c[1] + dy
            if 0 <= y < len(rows) and 0 <= x < 80 and rows[y][x] in PASS:
                n += 1
        if rows[c[1]][c[0]] in "#@" and n <= 1 and SEARCHED.get(c, 0) < 3:
            return seen[c][:1] if seen[c] else ""
        for k, (dx, dy) in DIRS.items():
            x, y = c[0] + dx, c[1] + dy
            if not (0 <= y < len(rows) and 0 <= x < 80) or (x, y) in seen:
                continue
            t = rows[y][x]
            if (t in PASS or t.isalpha() or t == ':' or t == '@' or (t in '|-' and game.obs.cell(x, y).color == 'brown')) and (x, y) not in BLOCK:
                seen[(x, y)] = seen[c] + k
                q.append((x, y))
    return None


def pray(game: Game) -> None:
    game.press("#")
    game.type("pray")
    if isinstance(game.need, YnNeed):
        game.press("y")
    for _ in range(12):
        if isinstance(game.need, AckNeed):
            print("PRAYTEXT", game.text()[:200].replace("\n", " | "))
            game.ack()
    print("PRAYMSG", [str(m.text) for m in game.obs.messages])
    print("prayed; HP", game.obs.status_text("hitpoints"), game.obs.status_text("hunger"))


def eat(game: Game) -> bool:
    game.press("e")
    n = game.need
    if isinstance(n, YnNeed) and n.prompt and "[" in n.prompt:
        letters = n.prompt.split("[")[1].split(" or")[0].split("]")[0].replace("-", "")
        if letters and letters[0].isalpha():
            game.press(letters[0])
            for _ in range(30):
                if isinstance(game.need, AckNeed):
                    game.ack()
                elif isinstance(game.need, YnNeed):
                    game.press("n")
                else:
                    break
            return True
    clear(game)
    return False


PRAYED = [0]
PRAY_DONE: list[int] = []


def adjacent_monster(game: Game) -> str | None:
    rows = game.obs.rows()
    h = hero(game)
    if h is None:
        return None
    for k, (dx, dy) in D8.items():
        x, y = h[0] + dx, h[1] + dy
        if 0 <= y < len(rows) and 0 <= x < 80 and (rows[y][x].isalpha() or rows[y][x] in ":&;'") and rows[y][x] != "@":
            return k
    return None


def main(game: Game) -> None:
    last = None
    stuck = 0
    for i in range(STEPS):
        clear(game)
        cur, mx = hp(game)
        hun = game.obs.status_text("hunger") or ""
        if "Weak" in hun or "Faint" in hun:
            pray(game); continue
        if "Hungry" in hun and PRAYED[0] < i - 30:
            PRAYED[0] = i
            if not eat(game):
                print("no food")
        m = adjacent_monster(game)
        if m:
            if (cur <= 5 or cur * 7 < mx) and not PRAY_DONE:
                PRAY_DONE.append(1)
                pray(game)
                continue
            game.press(m)
            if any("You kill" in str(x) or "You destroy" in str(x) for x in game.obs.messages):
                if "Hungry" in (game.obs.status_text("hunger") or ""):
                    game.press(m)
                    clear(game)
                    game.press("e")
                    nn = game.need
                    if isinstance(nn, YnNeed) and nn.prompt and "corpse" in nn.prompt:
                        ok = any(w in nn.prompt for w in ("jackal", "newt", "gnome", "rat", "hound", "orc", "dwarf", "goblin", "lizard", "gecko", "bat"))
                        print("corpse prompt:", nn.prompt)
                        game.press("y" if ok else "n")
                        for _ in range(30):
                            if isinstance(game.need, AckNeed):
                                game.ack()
                            elif isinstance(game.need, YnNeed):
                                game.press("n")
                            else:
                                break
                    clear(game)
            continue
        if cur * 10 < mx * 7:
            game.keys("20s")
            clear(game)
            if i % 10 == 0: print("rest", cur, mx)
            continue
        if ">" in "".join(game.obs.rows()):
            if descend(game):
                TRIED.clear(); BLOCK.clear()
            continue
        p = plan(game, False)
        if p is None:
            sp = plan_search(game)
            if sp is None:
                print("no plan"); break
            if sp == "":
                hh = hero(game)
                if hh: SEARCHED[hh] = SEARCHED.get(hh, 0) + 1
                game.keys("12s")
                clear(game)
                TRIED.clear()
                continue
            game.press(sp)
            continue
        h = hero(game)
        game.press(p)
        if any("locked" in str(m) for m in game.obs.messages):
            for _k in range(10):
                clear(game)
                game.press("^D")
                game.press(p)
                if not any("WHAMM" in str(m) for m in game.obs.messages):
                    break
        if hero(game) == h:
            if h is not None:
                BLOCK.add((h[0] + D8[p][0], h[1] + D8[p][1]))
            stuck += 1
            if stuck > 12:
                print("stuck"); break
        else:
            stuck = 0
        if stuck == 0 and ">" in "".join(game.obs.rows()) and plan(game, True) is None:
            pass
    clear(game)
    print(game.screen())
