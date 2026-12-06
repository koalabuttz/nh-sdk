# mypy: ignore-errors
import json, sys
from pathlib import Path
from nhsdk import InvalidAction, Game, settle, travel, travel_to, look, Fact, YnNeed, MenuNeed, AckNeed, KeyNeed, GameOver
from lib import *

SAFE = {'jackal','fox','coyote','newt','gecko','iguana','giant rat','sewer rat','grid bug','lichen','gnome','gnome lord','hobbit','goblin','hill orc','dwarf','large kobold_no','rock piercer','giant ant_no','acid blob_no'}
STATE = Path(__file__).with_name("state.json")
MAXACT = 400   # actions per run
MAXDEPTH_RULE = lambda xl: xl + 1  # allowed depth


def load(game):
    s = json.loads(STATE.read_text()) if STATE.exists() else {}
    if s.get("character") != game.character:
        s = {"character": game.character, "prayed": -9999, "visited": {}, "bad": {}, "peace": {}}
    return s


def save(s):
    STATE.write_text(json.dumps(s))


def pray(game, s):
    m = game.mark()
    game.press("#"); game.type("pray")
    if isinstance(game.need, YnNeed):
        game.press("y")
    settle(game)
    s["prayed"] = game.obs.stats.time
    print("PRAY:", game.since(m).messages)


def clear(game):
    for _ in range(10):
        if game.need is None or game.at_command:
            return
        n = game.need
        if isinstance(n, AckNeed):
            game.ack()
        elif isinstance(n, YnNeed) and "What do you want" in str(n):
            game.cancel()
        elif isinstance(n, YnNeed):
            print("YN:", game.screen().splitlines()[-1]); game.press("n")  # default no
        else:
            game.cancel()


def in_mines(game):
    game.press("#"); game.type("overview")
    t = game.text() if not game.at_command else ""
    print("OVERVIEW:", t.replace("\n", " | ")[:300])
    clear(game)
    return "Gnomish Mines" in t


def elbereth(game):
    m = game.mark()
    game.press("E"); 
    for _ in range(6):
        n = game.need
        scr = game.screen().splitlines()[-1]
        print("E>", scr)
        if isinstance(n, YnNeed):
            if "write in the dust with" in scr or "What do you want to write with" in scr:
                game.press("-")
            elif "add to the current" in scr:
                game.press("n")
            else:
                game.press("y")
        elif isinstance(n, MenuNeed):
            game.cancel(); break
        elif isinstance(n, AckNeed):
            game.ack()
        elif n.__class__.__name__ == "LineNeed":
            game.type("Elbereth"); 
            break
        else:
            break
    clear(game)
    print("ELB", [str(x.text) for x in game.since(m).messages])


def search_deadend(game, s, key, dist, r, hero):
    cnt = s.setdefault("srch", {}).setdefault(key, {})
    cands = []
    for (x, y) in dist:
        if r[y][x] != "#":
            continue
        n = sum(1 for dx, dy in DIRS.values() if 0 <= x+dx < 80 and 0 <= y+dy < 21 and (x+dx, y+dy) in dist)
        if n <= 1:
            cands.append((cnt.get("%d,%d" % (x, y), 0), abs(x-hero[0])+abs(y-hero[1]), (x, y)))
    if not cands:
        # fallback: any room cell far away
        pts = [q for q in dist if r[q[1]][q[0]] == "."]
        import random
        if not pts: return False
        c0 = random.choice(pts)
    else:
        cands.sort()
        c0 = cands[0][2]
    if hero != c0:
        res = travel(game, *c0)
        if res.reason not in ("arrived",):
            cnt["%d,%d" % c0] = cnt.get("%d,%d" % c0, 0) + 1
            return True
    game.count("s", 15)
    cnt["%d,%d" % c0] = cnt.get("%d,%d" % c0, 0) + 1
    print("SEARCHED", c0, cnt["%d,%d" % c0])
    return True


def main(game: Game) -> None:
    s = load(game)
    _orig = game.press
    def _safe(k):
        try:
            return _orig(k)
        except InvalidAction as e:
            print("INVALID", k, e)
            if game.need is not None and not game.at_command:
                try: game.cancel()
                except Exception: pass
            return game.obs
    game.press = _safe
    clear(game)
    if not s.get("invprint"):
        game.press("i"); print("INV", [r_.text for r_ in game.menu_rows() if r_.selectable]); game.cancel(); s["invprint"] = True
    acts = 0
    stuck = 0
    try:
        while acts < MAXACT:
            clear(game)
            if not game.at_command: break
            acts += 1
            st = game.obs.stats
            hung = str(st.hunger) in ('Hungry','Weak','Fainting')
            d = st.depth
            key = str(d)
            vis = set(map(tuple, s["visited"].get(key, [])))
            bad = set(map(tuple, s["bad"].get(key, [])))
            hero = game.obs.hero
            if st.hp * 10 >= st.hp_max * 9: s["rest"] = 0
            vis.add(hero)
            s["visited"][key] = [list(v) for v in vis]
            # emergencies
            if st.hp * 7 < st.hp_max * 2 or st.hp <= 5:
                if st.time - s["prayed"] > 1000 and st.time > 300:
                    pray(game, s); continue
            if hung and not s.get("nofood"):
                print("HUNGER", repr(st.hunger), st.time)
                m = game.mark()
                game.press("e")
                if isinstance(game.need, YnNeed):
                    game.press("d")
                clear(game)
                t = " ".join(str(x.text) for x in game.since(m).messages)
                print("EAT", t)
                if "anything to eat" in t:
                    s["nofood"] = True
                continue
            if hung and s.get("nofood") and not monsters(game):
                dist0, order0, r0 = bfs(game, set())
                cands = [tuple(k_[:2]) for k_ in s.get("kills", []) if k_[3] == d and st.time - k_[2] < 40 and tuple(k_[:2]) in dist0 and tuple(k_[:2]) not in map(tuple, s.setdefault("noeat", {}).get(key, []))]
                if cands:
                    cands.sort(key=lambda q: abs(q[0]-hero[0])+abs(q[1]-hero[1]))
                    c0 = cands[0]
                    if hero != c0:
                        rr = travel(game, *c0)
                        if rr.reason != "arrived":
                            if rr.reason in ("no_progress", "prompt"):
                                s["noeat"].setdefault(key, []).append(list(c0))
                            continue
                    game.press("e")
                    scr = game.screen().splitlines()[-1]
                    print("EATC", scr)
                    if isinstance(game.need, YnNeed) and ("corpse" not in scr or not any(w in scr for w in ("zombie", "mummy", "cockatrice", "chickatrice", "kobold", "were", "slime", "lizard", "acid"))) and not any(w in scr for w in ("zombie", "mummy", "cockatrice", "chickatrice", "kobold", "were", "slime", "lizard", "acid")):
                        game.press("y")
                    elif isinstance(game.need, YnNeed):
                        game.press("n"); 
                        if isinstance(game.need, YnNeed): game.press("q")
                    clear(game)
                    s["noeat"].setdefault(key, []).append(list(c0))
                    continue
            if st.hunger and str(st.hunger) in ("Weak", "Fainting") and st.time - s["prayed"] > 900:
                pray(game, s); continue
            if st.hp * 10 < st.hp_max * 7 and not monsters(game) and not hung and s.get("rest", 0) < 400 and not s.get("nofood"):
                game.count("s", 20); s["rest"] = s.get("rest", 0) + 20; continue
            # emergency
            if st.hp * 10 < st.hp_max * 7 and not [m_ for m_ in monsters(game) if m_[2] == '@' and max(abs(m_[0]-hero[0]),abs(m_[1]-hero[1]))<=1] and [m_ for m_ in monsters(game) if max(abs(m_[0]-hero[0]),abs(m_[1]-hero[1]))<=2] and st.time - s.get("elb", -99) > 15:
                s["elb"] = st.time
                elbereth(game)
                # rest on it
                game.count("s", 10); clear(game)
                continue
            # fight
            mons = monsters(game)
            adj = [(x, y, c) for (x, y, c) in mons if max(abs(x - hero[0]), abs(y - hero[1])) == 1 and (x, y) not in map(tuple, s["peace"].get(key, [])) and c not in "Ine" and not (c == "F" and "bright" not in str(game.obs.cell(x, y).color))]
            if adj:
                x, y, c = adj[0]
                k = step_dir(hero, (x, y))
                m = game.mark()
                game.press(k)
                if isinstance(game.need, YnNeed):
                    game.press("n")
                    s["peace"].setdefault(key, []).append([x, y])
                    print("peaceful?", c, (x, y))
                clear(game)
                msgs = game.since(m).messages
                if c == "@" and not any(("You hit" in x_.text or "You miss" in x_.text or "You kill" in x_.text or "You destroy" in x_.text or "bash" in x_.text) for x_ in msgs):
                    s["peace"].setdefault(key, []).append([x, y])
                if c == "@" and any(("credit" in x_.text or "swap places" in x_.text or "Hello" in x_.text or "Welcome" in x_.text or "You stop" in x_.text) for x_ in msgs):
                    s["peace"].setdefault(key, []).append([x, y])
                kn = [x_.text for x_ in msgs if "You kill the " in x_.text]
                if kn and game.obs.stats.hunger != "Satiated":
                    nm = kn[0].split("You kill the ")[1].rstrip("!.")
                    if nm in SAFE and not [m_ for m_ in monsters(game) if max(abs(m_[0]-hero[0]),abs(m_[1]-hero[1]))<=3]:
                        game.press(k); clear(game)
                        if game.obs.hero == (x, y):
                            game.press("e")
                            scr = game.screen().splitlines()[-1]
                            if isinstance(game.need, YnNeed) and "corpse" in scr and nm in scr:
                                game.press("y"); print("ATE", nm)
                            elif isinstance(game.need, YnNeed):
                                game.press("n")
                                if isinstance(game.need, YnNeed): game.press("q")
                            clear(game)
                if any(("You kill" in x_.text or "You destroy" in x_.text) for x_ in msgs):
                    s.setdefault("kills", []).append([x, y, game.obs.stats.time, d]); s["kills"] = s["kills"][-10:]
                print("FIGHT", c, [str(x) for x in msgs][:3], "hp", game.obs.stats.hp)
                continue
            # descend?
            dist, order, r = bfs(game, bad)
            tgt, _ = frontier(game, vis, bad)
            down = [(x, y) for (x, y) in dist if r[y][x] == ">"]
            stale = st.time - s.setdefault('arr', {}).setdefault(key, st.time) > 500
            if (tgt is None or stale) and d < MAXDEPTH_RULE(st.xl) + (1 if stale and tgt is None else 0) + (2 if (s.get('nofood') and hung) else 0):
                if s.get("onstairs") == [d, list(hero)]:
                    game.press(">"); clear(game); print("DESCEND ->", game.obs.stats.depth); s["onstairs"] = None
                    nd = game.obs.stats.depth
                    if nd > d and nd <= 5 and in_mines(game):
                        game.press("<"); clear(game)
                        s.setdefault("minebad", []).append([d, list(hero)])
                        print("was mines; back up")
                    continue
                mb = [tuple(m_[1]) for m_ in s.get("minebad", []) if m_[0] == d]
                downs = [q for q in down if q not in mb]
                if downs:
                    downs.sort(key=lambda q: abs(q[0]-hero[0])+abs(q[1]-hero[1]))
                    res = travel(game, *downs[0])
                elif mb and tgt is None:
                    game.count("s", 15); stuck += 1; continue
                elif mb:
                    res = None
                else:
                    res = travel_to(game, ">")
                if res is not None:
                    print("travel>", res.reason)
                    if res.reason == "arrived" or (res.reason == "stopped" and False):
                        s["onstairs"] = [d, list(game.obs.hero)]
                        continue
                    if res.reason in ("stopped",):
                        continue
                    if res.reason == "not_found" and tgt is None:
                        stuck += 1
                        if stuck % 4 == 0:
                            s["bad"][key] = []; s["visited"][key] = []
                        search_deadend(game, s, key, dist, r, hero)
                        continue
                    if res.reason == "no_progress" and tgt is None:
                        game.count("s", 10); continue

            elif tgt is None:
                stuck += 1
                if stuck % 4 == 0:
                    s["bad"][key] = []; s["visited"][key] = []
                search_deadend(game, s, key, dist, r, hero)
                continue
            # pickup items
            items = [(x, y) for (x, y) in dist if r[y][x] in "/" and (x, y) not in bad and (x,y) not in s.setdefault("looted", {}).setdefault(key, [])]
            if items:
                items.sort(key=lambda p: abs(p[0]-hero[0])+abs(p[1]-hero[1]))
                it = items[0]
                if hero != it:
                    res = travel(game, *it)
                    print('ITEM', hero, it, res.reason)
                    if res.reason in ("no_progress", "prompt", "not_at_command"):
                        bad.add(it); s["bad"][key] = [list(b) for b in bad]
                        continue
                    if res.reason != "arrived":
                        continue
                s["looted"][key].append(list(it))
                m = game.mark()
                game.press(",")
                if isinstance(game.need, MenuNeed):
                    print("PICK", [r_.text for r_ in game.menu_rows()])
                    game.select([r_ for r_ in game.menu_rows() if r_.selectable])
                clear(game)
                print("PICKUP", [str(x.text) for x in game.since(m).messages])
                continue
            # explore
            res = travel(game, *tgt)
            print('EXPL', hero, tgt, res.reason, [str(x.text) for x in res.outcome.messages][:2])
            if res.reason == "arrived":
                vis.add(tgt); s["visited"][key] = [list(v) for v in vis]
            elif res.reason in ("no_progress", "not_at_command", "prompt"):
                # walk manually one step
                nxt = path_first_step(dist, hero, tgt)
                k = step_dir(hero, nxt) if nxt else None
                if k:
                    m = game.mark()
                    game.press(k)
                    clear(game)
                    o = game.since(m)
                    if not o.moved:
                        txt = " ".join(str(x) for x in o.messages)
                        print("STEP fail", txt)
                        if "locked" in txt:
                            game.press("^D"); game.press(k); clear(game)
                        else:
                            bad.add(tgt); s["bad"][key] = [list(b) for b in bad]
                else:
                    bad.add(tgt); s["bad"][key] = [list(b) for b in bad]
    except GameOver:
        print("GAME OVER")
    finally:
        save(s)
        try:
            print(game.screen())
        except Exception:
            pass
        print("ending:", game.ending)
