"""Explore and descend. Run: nhsdk run b4sn1 bots/b4sn1/explore.py"""
import json
from collections import deque
from pathlib import Path

from nhsdk import AckNeed, Fact, Game, LineNeed, YnNeed, settle, travel, travel_to

STATE = Path(__file__).with_name("state.json")
MAX_ITERS = 500
STOP_DEPTH = 99

DIRS = {"h": (-1, 0), "l": (1, 0), "k": (0, -1), "j": (0, 1),
        "y": (-1, -1), "u": (1, -1), "b": (-1, 1), "n": (1, 1)}
WALK = set(".#<>{_+^")  # rough; walls drawn with | - are open doors only if orange


def load(game: Game) -> dict[str, object]:
    s: dict[str, object] = {}
    if STATE.exists():
        s = json.loads(STATE.read_text())
    if s.get("character") != game.character:
        s = {"character": game.character, "visited": {}, "bad": {}}
    return s


LOG = Path(__file__).with_name("run.log")


def note(game: Game, what: str) -> None:
    o = game.obs
    with LOG.open("a") as f:
        f.write("T%s hp%s %s %s | %s\n" % (o.stats.time, o.stats.hp, o.hero, what,
                "; ".join(m.text for m in (game.last.messages if game.last else []))[:200]))


def in_mines(game: Game) -> bool:
    game.press("#")
    game.type("overview")
    txt = game.text()
    settle(game)
    head = ""
    for line in txt.splitlines():
        if line and not line.startswith(" "):
            head = line
        if "You are here" in line:
            return "Mines" in head
    return False


def monsters(game: Game) -> list[tuple[int, int]]:
    o = game.obs
    assert o.hero is not None
    hx, hy = o.hero
    out = []
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            if dx == 0 and dy == 0:
                continue
            x, y = hx + dx, hy + dy
            if not (0 <= x < 80 and 0 <= y < 21):
                continue
            c = o.rows()[y][x]
            if (c.isalpha() or c in "&';:") and not o.fact(x, y) & (Fact.PET | Fact.STATUE):
                out.append((x, y))
    return out


def pick_food(game: Game) -> None:
    pass


def main(game: Game) -> None:
    st = load(game)
    visited: dict[str, list[list[int]]] = st["visited"]  # type: ignore
    bad: dict[str, int] = st["bad"]  # type: ignore
    settle(game)
    for k in list(bad):
        del bad[k]
    nogo = 0
    resets = 0
    elb: set[tuple[int, int]] = set()
    skipfood: set[tuple[int, int]] = set()
    eatfail = 0
    scount: dict[tuple[int, int], int] = {}
    exhausted = False
    nosearch = 0
    peaceful: set[tuple[int, int]] = set()
    for it in range(MAX_ITERS):
        if not game.at_command:
            r = settle(game)
            if not r.ok:
                print("PROMPT", r.need)
                if isinstance(game.need, YnNeed):
                    game.press("n")
                    settle(game)
                    nogo += 1
                    if nogo > 15:
                        break
                    continue
                break
        o = game.obs
        s = o.stats
        assert o.hero is not None
        hero = o.hero
        depth = int(s.depth or 1)
        hp = int(s.hp or 1)
        hpm = int(s.hp_max or 1)
        tm = int(s.time or 0)
        if depth >= STOP_DEPTH:
            break
        banned: dict[str, list[list[int]]] = st.setdefault("banned", {})  # type: ignore
        if st.get("checked") != depth:
            st["checked"] = depth
            if depth >= 3 and in_mines(game):
                lastd = st.get("lastdown")
                if lastd:
                    banned.setdefault(str(depth - 1), []).append(lastd)  # type: ignore
                note(game, "in mines, going up")
                game.press("<")
                settle(game)
                st["checked"] = depth - 1
                continue
        vis = {tuple(v) for v in visited.get(str(depth), [])}
        vis.add(hero)
        visited[str(depth)] = [list(v) for v in vis]
        hx, hy = hero
        STATE.write_text(json.dumps(st))
        # emergencies
        lastp = int(st.get("prayed_at", -5000))  # type: ignore
        canpray = tm - lastp > 500 and tm > 250
        if s.hunger in ("Weak", "Fainting") and canpray:
            m = game.mark()
            game.press("#"); game.type("pray")
            if isinstance(game.need, YnNeed):
                game.press("y")
            settle(game)
            note(game, "PRAYED weak: " + game.since(m).text.replace("\n", " ")[:150])
            st["prayed_at"] = tm
            continue
        if (s.hunger in ("Hungry", "Weak", "Fainting") and st.get("nofood")
                and not monsters(game) and eatfail < 6):
            rws = o.rows()
            if rws[hy][hx] != "%" or (hx, hy) in skipfood:
                best = None
                seenf = {hero}
                qf = deque([(hero, 0)])
                while qf:
                    (cx, cy), dist = qf.popleft()
                    if rws[cy][cx] == "%" and (cx, cy) not in skipfood and (cx, cy) != hero:
                        best = (cx, cy)
                        break
                    if dist > 25:
                        continue
                    for dx, dy in DIRS.values():
                        nx, ny = cx + dx, cy + dy
                        if (0 <= nx < 80 and 0 <= ny < 21 and (nx, ny) not in seenf
                                and rws[ny][nx] != " " and rws[ny][nx] not in "|-"):
                            seenf.add((nx, ny))
                            qf.append(((nx, ny), dist + 1))
                if best is not None:
                    rr = travel(game, *best)
                    note(game, "food travel %s %s" % (best, rr.reason))
                    if rr.reason in ("no_progress", "prompt"):
                        skipfood.add(best)
                        if rr.reason == "prompt":
                            settle(game)
                    continue
            else:
                game.press("e")
                txt = game.screen()
                note(game, "eat? " + str(game.need)[:120])
                if isinstance(game.need, YnNeed) and "eat it" in str(game.need.prompt):
                    pr = str(game.need.prompt)
                    if any(w in pr for w in ("kobold", "zombie", "mummy", "cockatrice", "chickatrice",
                                              "were", "ghoul", "lizard", "Medusa", "green slime", "bat",
                                              "acid", "soldier ant", "killer bee", "poisonous", "tengu")):
                        game.press("n")
                        skipfood.add((hx, hy))
                        game.cancel()
                    else:
                        game.press("y")
                        eatfail = 0
                else:
                    eatfail += 1
                    skipfood.add((hx, hy))
                    if not game.at_command:
                        game.cancel()
                settle(game)
                continue
        if (hp * 7 <= hpm or hp <= 5 or s.hunger in ("Weak", "Fainting")
                ):
            if tm - lastp > (800 if s.hunger in ("Weak", "Fainting") else 1100) and tm > 250:
                m = game.mark()
                game.press("#"); game.type("pray")
                if isinstance(game.need, YnNeed):
                    game.press("y")
                settle(game)
                note(game, "PRAYED: " + game.since(m).text.replace("\n", " ")[:150])
                st["prayed_at"] = tm
                STATE.write_text(json.dumps(st))
                continue
        if s.hunger in ("Hungry", "Weak", "Fainting") and not st.get("nofood"):
            game.press("e")
            if isinstance(game.need, YnNeed):
                print("EAT prompt", game.need)
                letters = game.need.letters
                game.select(letters[-1] if letters else "d")
            settle(game)
            if game.last is not None and not game.last.took_time:
                st["nofood"] = True
            continue
        ms = [m for m in monsters(game) if m not in peaceful]
        if ms and (hp * 3 < hpm or hero in elb) and hp * 10 < hpm * 9 and all(
                o.rows()[y][x] not in "@" for x, y in ms):
            if hero not in elb:
                m = game.mark()
                game.press("E")
                note(game, "E1 " + str(game.need)[:100])
                if isinstance(game.need, YnNeed) or True:
                    game.press("-")
                note(game, "E2 " + str(game.need)[:100] + game.screen()[:200].replace("\n", "|"))
                for _ in range(4):
                    if game.need is not None and not game.at_command:
                        nd = game.need
                        if isinstance(nd, YnNeed):
                            game.press("n")
                        elif isinstance(nd, LineNeed):
                            game.type("Elbereth")
                            break
                        elif isinstance(nd, AckNeed):
                            game.ack()
                        else:
                            break
                note(game, "E3 " + str(game.need)[:100])
                settle(game)
                elb.add(hero)
                note(game, "engraved: " + game.since(m).text.replace("\n", " ")[:150])
                continue
            game.keys("ms")
            note(game, "elbereth rest")
            continue
        if ms:
            x, y = ms[0]
            ch = o.rows()[y][x]
            if ch == "e":  # floating eye: never melee
                peaceful.add((x, y))
                continue
            d = [k for k, v in DIRS.items() if v == (x - hx, y - hy)][0]
            game.press(d)
            note(game, "attack %s %s" % (ch, d))
            if isinstance(game.need, YnNeed):
                print("Q", game.need)
                game.press("n")
                peaceful.add((x, y))
            settle(game)
            continue
        peaceful.clear()
        # on stairs down
        if o.rows()[hy][hx] == "" or False:
            pass
        down = [d2 for d2 in o.find(">") if list(d2) not in banned.get(str(depth), [])]
        xl = int(s.xl or 1)
        need = max(1, depth // 2)
        if hp * 10 < hpm * 7 and not st.get("norest") and not [c for c in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ" if False]:
            game.count("s", 15)
            note(game, "rest")
            continue
        if down and (xl >= need or exhausted) and bad.get("> %d" % depth, 0) < 3:
            if tuple(down[0]) == hero:
                st["lastdown"] = list(hero)
                game.press(">")
                settle(game)
                continue
            r = travel_to(game, ">")
            note(game, "travel > %s" % r.reason)
            if r.reason == "arrived":
                st["lastdown"] = list(game.obs.hero or (0, 0))
                game.press(">")
                settle(game)
                continue
            if r.reason in ("no_progress",):
                dx0 = max(-1, min(1, down[0][0] - hx)); dy0 = max(-1, min(1, down[0][1] - hy))
                for k2, v2 in DIRS.items():
                    if v2 == (dx0, dy0):
                        game.press(k2)
                        settle(game)
                bad["> %d" % depth] = bad.get("> %d" % depth, 0) + 1
                if bad["> %d" % depth] > 12:
                    print("cannot reach >")
                    break
                if bad["> %d" % depth] <= 2:
                    continue
            else:
                continue
        # frontier BFS
        rows = o.rows()
        def walk(x: int, y: int) -> bool:
            ch = rows[y][x]
            if ch in "|-":
                return o.cell(x, y).color in ("brown", "orange", "yellow")
            return ch != " "
        def frontier(x: int, y: int) -> bool:
            if (x, y) in vis or bad.get("%d,%d,%d" % (depth, x, y), 0) >= 2:
                return False
            nb = 0
            unk = 0
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if dx or dy:
                        nx, ny = x + dx, y + dy
                        if 0 <= nx < 80 and 0 <= ny < 21:
                            if rows[ny][nx] == " ":
                                unk += 1
                            elif walk(nx, ny):
                                nb += 1
            return unk > 0 or rows[y][x] == "+"
        seen = {hero: 0}
        q = deque([hero])
        target = None
        while q:
            cx, cy = q.popleft()
            if (cx, cy) != hero and frontier(cx, cy):
                target = (cx, cy)
                break
            for dx, dy in DIRS.values():
                nx, ny = cx + dx, cy + dy
                if 0 <= nx < 80 and 0 <= ny < 21 and (nx, ny) not in seen and walk(nx, ny):
                    seen[(nx, ny)] = 1
                    q.append((nx, ny))
        if target is None:
            if resets < 2 and nosearch >= 2:
                resets += 1
                visited[str(depth)] = [list(hero)]
                note(game, "reset visited")
                continue
            exhausted = True
            cands = [(x, y) for y in range(21) for x in range(80)
                     if walk(x, y) and rows[y][x] in "#.+" and any(
                         0 <= x + a < 80 and 0 <= y + b < 21 and rows[y + b][x + a] == " "
                         for a in (-1, 0, 1) for b in (-1, 0, 1))]
            cands += [(x, y) for y in range(21) for x in range(80)
                      if rows[y][x] == "." and (x, y) not in cands and any(
                          0 <= x + a < 80 and 0 <= y + b < 21 and rows[y + b][x + a] in "|-"
                          for a in (-1, 0, 1) for b in (-1, 0, 1))]
            if not cands:
                cands = [hero]
            cands.sort(key=lambda c: (scount.get(c, 0), max(abs(c[0] - hx), abs(c[1] - hy))))
            c0 = cands[0]
            if c0 != hero:
                travel(game, *c0)
            game.count("s", 15)
            fh = game.obs.hero
            if fh is not None:
                scount[fh] = scount.get(fh, 0) + 1
            note(game, "search at %s" % (fh,))
            nosearch += 1
            if nosearch > 40:
                break
            continue
        r = travel(game, *target)
        note(game, "travel %s %s" % (target, r.reason))
        newh = game.obs.hero
        if newh is not None and newh != hero:
            par = {hero: hero}
            q2 = deque([hero])
            while q2 and newh not in par:
                cx, cy = q2.popleft()
                for dx, dy in DIRS.values():
                    nx, ny = cx + dx, cy + dy
                    if 0 <= nx < 80 and 0 <= ny < 21 and (nx, ny) not in par and walk(nx, ny):
                        par[(nx, ny)] = (cx, cy)
                        q2.append((nx, ny))
            cur = newh
            while cur in par and cur != hero:
                vis.add(cur)
                cur = par[cur]
            visited[str(depth)] = [list(v) for v in vis]
        if r.reason in ("no_progress", "stopped"):
            k = "%d,%d,%d" % (depth, *target)
            if r.reason == "no_progress":
                bad[k] = bad.get(k, 0) + 1
            # maybe a closed door: step into it, kick if locked
            nh = game.obs.hero
            tx, ty = target
            if nh is not None and rows[ty][tx] == "+" and max(abs(tx - nh[0]), abs(ty - nh[1])) == 1:
                d = [k2 for k2, v in DIRS.items() if v == (tx - nh[0], ty - nh[1])][0]
                for _ in range(6):
                    game.press(d)
                    settle(game)
                    txt = " ".join(m.text for m in (game.last.messages if game.last else []))
                    note(game, "door " + d)
                    if "locked" in txt or "WHAMM" in txt:
                        game.press("^D")
                        game.press(d)
                        settle(game)
                    elif game.obs.rows()[ty][tx] != "+":
                        break
        elif r.reason == "prompt":
            if isinstance(game.need, YnNeed):
                k = "%d,%d,%d" % (depth, *target)
                bad[k] = bad.get(k, 0) + 5
                game.press("n")
            settle(game)
    STATE.write_text(json.dumps(st))
    print(game.screen())
