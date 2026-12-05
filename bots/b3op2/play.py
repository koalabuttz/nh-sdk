"""Main play loop: explore, fight, descend."""
import os
import time

from nhsdk import Game, travel
from lib import Bot, clear, monsters, new_msgs

MAXSEC = float(os.environ.get("B3_SEC", "300"))
MAXTURNS = int(os.environ.get("B3_TURNS", "3000"))
DEBUG = bool(os.environ.get("B3_DEBUG"))


def main(game: Game) -> None:
    b = Bot(game)
    g = game
    clear(g)
    t_start = b.turn
    b.note("start")
    level_t0: dict[str, int] = b.st.setdefault("level_t0", {})
    mines: dict[str, list[int]] = b.st.setdefault("mines_down", {})
    idle = 0
    last_t = b.turn
    while time.time() - b.start < MAXSEC and b.turn - t_start < MAXTURNS:
        if b.turn == last_t:
            idle += 1
        else:
            idle = 0
            last_t = b.turn
        if idle > 25 and g.at_command:
            b.note("idle loop; searching")
            g.count("s", 5)
            clear(g)
            idle = 0
            continue
        if g.closed or g.need is None:
            break
        clear(g)
        if g.need is None:
            break
        b.mark_near()
        key = "%s:%d" % (b.st.get("branch", "D"), b.dl)
        level_t0.setdefault(key, b.turn)
        hp_now = g.obs.stats.hp or 0
        if hp_now < int(b.st.get("last_hp", 0)):
            b.st["hurt_t"] = b.turn
        b.st["last_hp"] = hp_now
        hz = str(g.obs.stats.hunger)
        if hz != b.st.get("last_hunger"):
            b.note("hunger status now %s (last prayer T%s)" % (hz, b.st.get("last_pray")))
            b.st["last_hunger"] = hz
        if "Weak" in hz or "Faint" in hz:
            b.handle_hunger()
        if b.emergency():
            continue
        if b.fight():
            continue
        if b.zap_eye():
            continue
        if b.lure_eye():
            continue
        if b.st.get("want_pickup"):
            h = g.obs.hero
            if h is not None:
                ws = [p for p in g.obs.find(")") if max(abs(p[0]-h[0]), abs(p[1]-h[1])) <= 8]
                if ws:
                    hx, hy = h
                    ws.sort(key=lambda p: max(abs(p[0]-hx), abs(p[1]-hy)))
                    if b.goto(*ws[0]) == "arrived":
                        b.pickup_weapons()
                        b.st["want_pickup"] = False
                        b.rewield()
                        continue
                else:
                    b.st["want_pickup"] = False
                    b.rewield()
        b.handle_hunger()
        hs = str(g.obs.stats.hunger)
        if b.lastkill and ("Satiated" not in hs) and b.turn - b.lastkill[2] < 30:
            name, pos, _ = b.lastkill
            b.lastkill = None
            if b.goto(*pos) == "arrived":
                b.try_eat_corpse_here(name)
            continue
        if b.check_food():
            continue
        if b.check_armor():
            continue
        if b.check_missiles():
            continue
        if b.engage():
            if DEBUG:
                b.note("engage %s" % (b.visible_hostiles(),))
            continue
        if b.hp_frac() < 0.6 and not b.visible_hostiles():
            b.rest(0.85, 300)
            continue
        lv = b.lvl()
        downs = [list(p) for p in lv.get("downs", [])]
        for p in g.obs.find(">"):
            if list(p) not in downs:
                downs.append(list(p))
        lv["downs"] = downs
        bad_down = mines.get(str(b.dl))
        dfl: dict[str, int] = lv.setdefault("down_fails", {})
        if b.turn - int(lv.get("dfail_reset", 0)) > 400:
            lv["down_fails"] = dfl = {}
            lv["dfail_reset"] = b.turn
        cands = [p for p in downs if p != bad_down
                 and dfl.get("%d,%d" % (p[0], p[1]), 0) < 4]
        f = b.frontier()
        on_level = b.turn - level_t0[key]
        xl = g.obs.stats.xl or 1
        if b.turn < int(b.st.get("avoid_down_until", 0)):
            cands = []
        if downs and b.turn - int(b.st.get("why_t", 0)) > 500:
            b.st["why_t"] = b.turn
            b.note("downs %s cands %s frontier %s on_level %d dfails %s mines %s" % (
                downs, cands, f if False else "?", b.turn - level_t0[key], dfl, bad_down))
        if cands and ((f is None and xl >= b.dl - 1)
                      or (on_level > 800 and xl >= b.dl - 1)
                      or on_level > 2000 or xl >= b.dl + 4):
            if b.hp_frac() < 0.8 and not b.visible_hostiles():
                b.rest(0.9, 300)
                if b.hp_frac() < 0.8:
                    continue
            dfails: dict[str, int] = lv.setdefault("down_fails", {})
            cands.sort(key=lambda p: dfails.get("%d,%d" % (p[0], p[1]), 0))
            tgt = cands[0]
            h = g.obs.hero
            if h is not None and list(h) != tgt and \
                    dfails.get("%d,%d" % (tgt[0], tgt[1]), 0) >= 3:
                b.note("walking to > %s by my own path" % (tgt,))
                for _ in range(60):
                    if b.adjacent_hostiles() or g.obs.hero is None or list(g.obs.hero) == tgt:
                        break
                    if not b.step_toward(tgt[0], tgt[1]):
                        break
                if g.obs.hero is not None and list(g.obs.hero) != tgt:
                    kk = "%d,%d" % (tgt[0], tgt[1])
                    dfails[kk] = dfails.get(kk, 0) + 1
                continue
            if h is None or list(h) != tgt:
                cur = g.log.cursor
                r = travel(g, tgt[0], tgt[1])
                clear(g)
                b.mark_near()
                if g.obs.hero == h:
                    kk = "%d,%d" % (tgt[0], tgt[1])
                    dfails[kk] = dfails.get(kk, 0) + 1
                    b.note("travel to > %s failed (%s): %s" % (tgt, r.reason, " | ".join(new_msgs(g, cur))[-150:]))
                    b.kick_adjacent_door()
                continue
            cur = g.log.cursor
            d0 = b.dl
            g.press(">")
            clear(g)
            b.note("descend: %s" % " | ".join(new_msgs(g, cur)))
            if b.dl > d0:
                b.st["branch"] = "D"
                b.on_new_level()
                if b.st["branch"] == "M":
                    mines[str(d0)] = tgt
                    g.press("<")
                    clear(g)
                    b.st["branch"] = "D"
                    b.note("left the Mines, back up")
                b.save()
            continue
        if f is not None:
            r2 = b.goto(*f)
            if DEBUG:
                b.note("frontier %s -> %s hero %s" % (f, r2, g.obs.hero))
            if r2 != "arrived" and b.kick_adjacent_door():
                continue
            continue
        if b.push_boulder():
            continue
        sp = b.search_spot()
        if sp is None:
            b.note("no search spot; resetting search memory and bad list")
            lv["searched"] = {}
            lv["bad"] = []
            lv["fails"] = {}
            g.count("s", 10)
            continue
        r3 = b.goto(*sp)
        if DEBUG:
            b.note("search spot %s -> %s" % (sp, r3))
        if g.obs.hero and tuple(g.obs.hero) == sp:
            clear(g)
            g.count("s", 15)
            clear(g)
            k = "%d,%d" % sp
            lv["searched"][k] = lv["searched"].get(k, 0) + 15

    b.save()
    b.note("end of run")
    print(g.screen())
