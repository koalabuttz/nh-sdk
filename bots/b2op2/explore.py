"""Explore the level, fight what is adjacent, descend when '>' is found.

Tunables at the top.  Stops on low HP without prayer, on reaching MAX_DESCENTS,
or after MAX_ACTIONS.
"""
from __future__ import annotations

import os
import re

from nhsdk import Game, KeyNeed, YnNeed

import lib
from lib import S, DIRS

MAX_ACTIONS = int(os.environ.get("ACTS", "2500"))
MAX_DESCENTS = int(os.environ.get("DESC", "3"))
FULL_EXPLORE = False  # explore whole level before descending
XL_MARGIN = 2
VERBOSE = os.environ.get("V", "") == "1"
AVOID_MINES = os.environ.get("MINES", "") != "1"  # also full-explore while XL < depth + XL_MARGIN


def main(game: Game) -> None:
    try:
        run(game)
    except lib.Stop as e:
        print("STOP:", e)


def run(game: Game) -> None:
    st = S()
    g = game
    lib.settle(g, st)
    descents = 0
    blocked: set[tuple[int, int]] = set()
    corpse: tuple[int, int, str, int] | None = None
    no_food = False
    hits: dict[tuple[int, int], int] = {}
    elb_hp = 0
    under_fire = -999
    last_clear = -1
    last_clear = -1
    stuck = 0
    lastpos = (-1, -1)
    lastlvl = lib.dlvl(g)
    for i in range(MAX_ACTIONS):
        lib.settle(g, st)
        msgs = list(lib.RECENT)
        lib.RECENT.clear()
        if not isinstance(g.need, KeyNeed):
            print("unexpected need", g.need)
            break
        dl = lib.dlvl(g)
        if dl != lastlvl:
            lib.STATUES.clear()
            blocked.clear()
            lib.BAD_EDGES.clear()
            lastlvl = dl
        lv = st.level(dl)
        pos = lib.hero(g)
        if pos not in [tuple(v) for v in lv["visited"]]:
            lv["visited"].append(list(pos))
        rows = lib.grid(g)
        for y, r in enumerate(rows):
            for x, ch in enumerate(r):
                if ch == ">":
                    lv.setdefault("downs", [])
                    if [x, y] not in lv["downs"]:
                        lv["downs"].append([x, y])
                elif ch == "<":
                    lv["up"] = [x, y]
        h, hm = lib.hp(g)
        # ---- emergencies
        poly = "were" in (g.obs.status_text("title") or "").lower()
        adj = [p for p in lib.neighbors(*pos) if lib.is_monster(g, *p)]
        if any("feverish" in m for m in msgs):
            st.d["lycan"] = True
        if st.d.get("lycan") and not poly and lib.can_pray(g, st):
            print("PRAYING for lycanthropy")
            out = lib.pray(g, st)
            if any("purified" in m for m in out):
                st.d["lycan"] = False
            continue
        if not poly and h < max(6, hm // 7) and lib.can_pray(g, st):
            print("PRAYING at hp", h, hm)
            lib.pray(g, st)
            continue
        if not poly and h < hm * 0.4 and adj:
            up = lv.get("up")
            if up is not None and tuple(up) == pos:
                print("FLEEING upstairs at hp", h, hm)
                lib.cmd(g, st, "<")
                continue
            if up is not None:
                uxy = (up[0], up[1])
                upath = lib.bfs(g, pos, lambda x, y: (x, y) == uxy, blocked)
                if upath is not None and len(upath) <= 40 and not lib.is_monster(g, *upath[0]):
                    lib.step(g, st, (upath[0][0] - pos[0], upath[0][1] - pos[1]))
                    continue
            if st.d.get("elb") != [dl, list(pos)]:
                print("LOW HP, engraving Elbereth", h, hm)
                lib.engrave_elbereth(g, st)
                st.d["elb"] = [dl, list(pos)]
                elb_hp = h
                continue
            if h >= elb_hp:
                # on our Elbereth and not being hurt: wait a turn
                lib.wait_turn(g, st)
                elb_hp = h
                continue
            print("hurt while on Elbereth; fighting back", h, hm)
            st.d["elb"] = [dl, [-1, -1]]  # don't re-engrave here; fight
        if not poly and h < hm * 0.5 and not adj and lib.turn(g) - under_fire > 30:
            print("resting at hp", h, hm)
            out = lib.cmd(g, st, "20s")
            if lib.hp(g)[0] < h:
                print("hurt while resting; not resting for a while")
                under_fire = lib.turn(g)
            continue
        if not poly and h < hm * 0.5 and lib.turn(g) - under_fire <= 30:
            up = lv.get("up")
            if up is not None and tuple(up) == pos:
                print("FLEEING upstairs (under fire) at hp", h, hm)
                lib.cmd(g, st, "<")
                under_fire = -999
                continue
            if up is not None:
                uxy = (up[0], up[1])
                upath = lib.bfs(g, pos, lambda x, y: (x, y) == uxy, blocked)
                if upath is not None and not lib.is_monster(g, *upath[0]):
                    lib.step(g, st, (upath[0][0] - pos[0], upath[0][1] - pos[1]))
                    continue
        if any("You see here" in m and any(f in m for f in lib.FOODS + ("dagger",)) for m in msgs) \
                or any("Things that are here" in m and any(f in m for f in lib.FOODS) for m in msgs) \
                or any("several objects here" in m for m in msgs):
            print("picking up food")
            if lib.pickup_food(g, st):
                no_food = False
            continue
        hu = lib.hunger(g)
        if hu in ("Weak", "Fainting") and lib.turn(g) - int(st.d["last_pray"]) > 900 \
                and lib.turn(g) - int(st.d.get("hunger_pray_try", -9999)) > 300:
            st.d["hunger_pray_try"] = lib.turn(g)
            print("PRAYING for hunger")
            lib.pray(g, st)
            continue
        if hu != "Satiated" and not any(
                lib.is_monster(g, x, y) and lib.classify(g, st, x, y) == "hostile"
                for x, y in lib.neighbors(*pos)):
            if corpse is not None and lib.turn(g) - corpse[3] < 40 and corpse[2] in lib.SAFE_CORPSES:
                cxy = (corpse[0], corpse[1])
                if pos == cxy:
                    print("eating corpse", corpse)
                    lib.eat_corpse_here(g, st)
                    corpse = None
                    continue
                cp = lib.bfs(g, pos, lambda x, y: (x, y) == cxy, blocked)
                if cp is not None and len(cp) < 15:
                    lib.step(g, st, (cp[0][0] - pos[0], cp[0][1] - pos[1]))
                    continue
                corpse = None
            if not no_food and hu in ("Hungry", "Weak", "Fainting"):
                print("eating from pack, hunger:", hu)
                if not lib.eat_food(g, st):
                    print("no food!")
                    no_food = True
                continue
        # ---- food hunt: visit unchecked '%' squares while we carry no food
        if no_food and not adj:
            checked = lv.setdefault("food_checked", [])
            if list(pos) not in checked and g.obs.cell(*pos).char != "%":
                pass
            fset = {(x, y) for y, r in enumerate(rows) for x, ch in enumerate(r)
                    if ch == "%" and [x, y] not in checked}
            if pos in fset or [pos[0], pos[1]] in checked:
                pass
            if fset:
                fp = lib.bfs(g, pos, lambda x, y: (x, y) in fset, blocked)
                if fp is not None and len(fp) <= 25:
                    if VERBOSE:
                        print("T%d food hunt %s -> %s" % (lib.turn(g), pos, fp[-1]))
                    if len(fp) == 1:
                        checked.append(list(fp[0]))
                    lib.step(g, st, (fp[0][0] - pos[0], fp[0][1] - pos[1]))
                    continue
        # ---- adjacent monsters
        target = None
        for (dx, dy) in DIRS:
            x, y = pos[0] + dx, pos[1] + dy
            if lib.is_monster(g, x, y) and not lib.is_avoid(g, x, y):
                if hits.get((x, y), 0) > 40:
                    continue
                if lib.classify(g, st, x, y) == "hostile":
                    target = (dx, dy)
                    break
        if target is not None:
            txy = (pos[0] + target[0], pos[1] + target[1])
            hits[txy] = hits.get(txy, 0) + 1
            out = lib.fight(g, st, target)
            st.d["elb"] = None
            if any("You kill" in m or "destroy" in m for m in out):
                hits.clear()
            for m in out:
                mm = re.search(r"You kill (?:the |it)(.*?)!", m)
                if mm:
                    corpse = (pos[0] + target[0], pos[1] + target[1],
                              mm.group(1).strip(), lib.turn(g))
                    print("corpse candidate", corpse)
            continue
        # ---- plan
        downs = [tuple(d) for d in lv.get("downs", []) if list(d) not in lv.get("avoid", [])]
        down = downs[0] if downs else None
        if pos in downs:
            down = pos
        full = FULL_EXPLORE or lib.xl(g) < lib.depth(g) + XL_MARGIN
        visited = {tuple(v) for v in lv["visited"]}

        def frontier(x: int, y: int) -> bool:
            if (x, y) in visited or not lib.passable(g, x, y):
                return False
            return any(rows[ny][nx] == " " for nx, ny in lib.neighbors(x, y))
        fpath = lib.bfs(g, pos, frontier, blocked) if full or down is None else None
        want_down = down is not None and (not full or fpath is None)
        if want_down and down == pos:
            if h < hm * 0.7:
                lib.cmd(g, st, "20s")
                continue
            if descents >= MAX_DESCENTS:
                print("on stairs; stopping before descent")
                break
            here = list(pos)
            lib.cmd(g, st, ">")
            descents += 1
            st.level(lib.dlvl(g))["up"] = list(lib.hero(g))
            if 2 <= lib.depth(g) <= 5 and AVOID_MINES:
                ov = lib.overview(g, st)
                cur = ov.split("You are here")[0]
                heads = [ln for ln in cur.splitlines() if ln and not ln.startswith(" ")]
                if heads and "Mines" in heads[-1]:
                    print("This is the Gnomish Mines; going back up")
                    lib.cmd(g, st, "<")
                    lv.setdefault("avoid", []).append(here)
                    descents -= 1
            st.save()
            st.save()
            continue
        path = None
        goal = "frontier"
        if want_down:
            dset = set(downs)
            path = lib.bfs(g, pos, lambda x, y: (x, y) in dset, blocked)
            goal = "down"
        if path is None:
            path = fpath if fpath is not None else lib.bfs(g, pos, frontier, blocked)
            goal = "frontier"
        if path is None and fpath is None:
            lib.ALLOW_AVOID[0] = True
            path = lib.bfs(g, pos, frontier, blocked)
            lib.ALLOW_AVOID[0] = False
        if path is None and (blocked or lib.BAD_EDGES) and lib.turn(g) != last_clear:
            last_clear = lib.turn(g)
            print("no path; clearing blocked squares")
            blocked.clear()
            lib.BAD_EDGES.clear()
            continue
        if path is None:
            searched = lv["searched"]
            k = "%d,%d" % pos

            def search_spot(x: int, y: int) -> bool:
                if not lib.passable(g, x, y):
                    return False
                deadend = rows[y][x] in "#@" and sum(
                    1 for nx, ny in lib.neighbors(x, y) if lib.passable(g, nx, ny)) <= 1
                if searched.get("%d,%d" % (x, y), 0) >= (45 if deadend else 15):
                    return False
                walls = sum(1 for nx, ny in lib.neighbors(x, y)
                            if rows[ny][nx] == " " or lib.is_wall(g, nx, ny))
                return walls >= 3
            if search_spot(*pos):
                if VERBOSE:
                    print("T%d searching at %s" % (lib.turn(g), pos))
                lib.cmd(g, st, "15s")
                searched[k] = searched.get(k, 0) + 15
                continue
            path = lib.bfs(g, pos, search_spot, blocked)
            if path is None:
                print("nothing left to search; stopping")
                break
        nxt = path[0]
        d = (nxt[0] - pos[0], nxt[1] - pos[1])
        if VERBOSE:
            print("T%d pos %s goal %s -> %s (len %d)" % (lib.turn(g), pos, goal, path[-1], len(path)))
        if lib.is_avoid(g, *nxt) and lib.classify(g, st, *nxt) == "avoid":
            # throw our dagger at a passive monster blocking the way
            if lib.has_item(g, st, "b"):
                lib.throw(g, st, "b", d)
            else:
                lib.cmd(g, st, "5s")  # wait for it to move
            stuck += 1
            if stuck >= 8:
                blocked.add(nxt)
                stuck = 0
            continue
        if lib.is_monster(g, *nxt) and lib.classify(g, st, *nxt) != "hostile":
            # peaceful/avoid in the way: wait a turn, then route around
            lib.cmd(g, st, "s")
            stuck += 1
            if stuck >= 3:
                blocked.add(nxt)
                stuck = 0
            continue
        out = lib.step(g, st, d)
        if any("locked" in m for m in out):
            print("locked door, kicking")
            for _ in range(6):
                lib.settle(g, st)
                g.press("^D")
                if isinstance(g.need, KeyNeed) and g.need.kind == "direction":
                    g.press(DIRS[d])
                o2 = lib.settle(g, st)
                if any("WHAMM" not in m for m in o2) and not lib.is_door(g, *nxt):
                    break
                if not lib.is_door(g, *nxt) or g.obs.cell(*nxt).char != "+":
                    break
        newpos = lib.hero(g)
        if any("in the way" in m for m in out):
            lib.cmd(g, st, "s")
            continue
        if newpos == pos and not any(lib.is_monster(g, *nxt) for _ in [0]):
            stuck += 1
            if stuck >= 2:
                lib.BAD_EDGES.add((pos, nxt))
            if stuck >= 6:
                blocked.add(nxt)
                stuck = 0
        else:
            stuck = 0
        if i % 50 == 0:
            st.save()
    st.save()
    print(g.screen())
    print("turn", lib.turn(g), "hp", lib.hp(g), "dl", lib.dlvl(g))
