import sys, re
sys.path.insert(0, "/home/user/nh-sdk/bots/sn2")
from nhsdk import Game, GameOver, KeyNeed, YnNeed, InvalidAction
import lib

STEPS = int(open("/home/user/nh-sdk/bots/sn2/steps.txt").read().strip() or "100")
visited: set[tuple[int, int]] = set()
stairs: set[tuple[int, int]] = set()
ring: list[str] = []
pending: list[tuple[int, int]] = []
SAFE = {'jackal','newt','rat','gnome','hobbit','lichen','blob','bug','dog','kitten','bat','gecko','imp','homunculus','manes','pony','lizard','centipede','worm','fox','coyote','sewer','giant','goblin','orc','dwarf','mold','sac','spider'}
pct: set[tuple[int, int]] = set()
bad: set[tuple[int, int]] = set()
PF = '/home/user/nh-sdk/bots/sn2/pray.txt'


def lastpray() -> int:
    try:
        return int(open(PF).read().strip())
    except Exception:
        return -5000


def setpray(t: int) -> None:
    open(PF, 'w').write(str(t))



def msgs(game: Game) -> str:
    return " | ".join(m.text for m in game.obs.messages)


def frontier(game: Game, x: int, y: int) -> bool:
    if (x, y) in visited:
        return False
    if not lib.passable(game, x, y):
        return False
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        if lib.at(game, x + dx, y + dy) == " " and 0 <= x + dx < 80 and 0 <= y + dy < 21:
            return True
    return False


def adjacent_hostile(game: Game) -> str | None:
    h = lib.hero(game)
    if h is None:
        return None
    for k, (dx, dy) in lib.DIRS.items():
        ch = lib.at(game, h[0] + dx, h[1] + dy)
        if (ch.isalpha() or ch in "&:;") and game.obs.cell(h[0] + dx, h[1] + dy).style != 32:
            c = game.obs.cell(h[0] + dx, h[1] + dy)
            return k
    return None


def main(game: Game) -> None:
    lastpos = None
    exhausted = False
    nofood = False
    stuck = 0
    try:
        for i in range(STEPS):
            ring.append(msgs(game) + " HP=" + game.obs.status['hitpoints'].text)
            del ring[:-8]
            nn = game.need
            if isinstance(nn, YnNeed) and "vapor" in (nn.prompt or ""):
                game.press("y")
                continue
            lib.clear(game)
            h = lib.hero(game)
            if h is None:
                break
            visited.add(h)
            for yy, rr in enumerate(lib.rows(game)):
                for xx, cc in enumerate(rr):
                    if cc == ">":
                        stairs.add((xx, yy))
            xl = int(game.obs.status["experience-level"].text)
            dl = int(game.obs.status["dungeon-level"].text.split(":")[-1])
            ready = xl + 2 >= dl or exhausted
            if h in stairs and ready:
                lvl = game.obs.status["dungeon-level"].text
                game.press(">")
                lib.clear(game)
                if game.obs.status["dungeon-level"].text != lvl:
                    visited.clear(); stairs.clear(); exhausted = False
                    print("DESCENDED to", game.obs.status["dungeon-level"].text)
                else:
                    stairs.discard(h)
                continue
            cur, mx = lib.hp(game)
            s = game.obs.status
            hunger = s["hunger"].text if "hunger" in s else ""
            turn = int(s["time"].text)
            if (cur * 7 <= mx or cur <= 5 or any(("Food" in c.text or "Ill" in c.text) for c in game.obs.conditions) or "Weak" in hunger or "Faint" in hunger) and turn - lastpray() > 1000 and turn > 150:
                setpray(turn)
                print("LOW HP, praying", cur, mx)
                game.press("#")
                if game.need and game.need.kind in ("extcmd", "line"):
                    game.type("pray")
                for _ in range(8):
                    if isinstance(game.need, YnNeed):
                        game.press("y")
                    elif game.need is not None and game.need.kind == "ack":
                        game.ack()
                    else:
                        break
                lib.clear(game)
                continue
            if "Hungry" in hunger and not nofood:
                game.press("e")
                n = game.need
                if not isinstance(n, YnNeed):
                    nofood = True
                if isinstance(n, YnNeed):
                    mm = re.search(r"\[([a-zA-Z])", n.prompt or "")
                    if mm:
                        game.press(mm.group(1))
                    else:
                        game.cancel(); print("nothing to eat"); nofood = True
                lib.clear(game)
                continue
            if pending and not adjacent_hostile(game) and "Satiated" not in hunger:
                tgt = pending[0]
                if h == tgt:
                    pending.pop(0)
                    game.press("e")
                    n = game.need
                    if isinstance(n, YnNeed) and "eat it" in (n.prompt or ""):
                        game.press("y")
                        print("eating corpse")
                    else:
                        game.cancel()
                    lib.clear(game)
                    continue
                st = lib.bfs(game, lambda x, y: (x, y) == tgt)
                if st is None or len(pending) > 3:
                    pending.pop(0)
                else:
                    game.press(st)
                    continue
            if False:
                k2 = adjacent_hostile(game)
                if not k2:
                    if (h in bad):
                        pass
                    elif lib.at(game, h[0], h[1]) == "@" and h in pct:
                        game.press("e")
                        n = game.need
                        if isinstance(n, YnNeed) and "eat it" in (n.prompt or ""):
                            game.press("y")
                        else:
                            game.cancel()
                        bad.add(h)
                        lib.clear(game)
                        continue
                    pct.clear()
                    for yy, rr in enumerate(lib.rows(game)):
                        for xx, cc in enumerate(rr):
                            if cc == "%" and (xx, yy) not in bad:
                                pct.add((xx, yy))
                    st = lib.bfs(game, lambda x, y: (x, y) in pct)
                    if st:
                        game.press(st)
                        continue
            k = adjacent_hostile(game)
            if k:
                game.press("F" if False else k)
                m = msgs(game)
                mk = re.search(r"You (?:kill|destroy) (?:the )?([a-z ]+)!", m)
                if mk and mk.group(1).split()[-1] in SAFE:
                    pending.append((h[0] + lib.DIRS[k][0], h[1] + lib.DIRS[k][1]))
                    print("killed", mk.group(1))
                if "Really attack" in m or isinstance(game.need, YnNeed):
                    game.press("n")
                continue
            # stairs
            down = [(x, y) for y, r in enumerate(lib.rows(game)) for x, c in enumerate(r) if c == ">"]
            if down and ready:
                if not lib.at(game, h[0], h[1]) == ">":
                    pass
                step = lib.bfs(game, lambda x, y: lib.at(game, x, y) == ">")
                if step:
                    game.press(step)
                    m = msgs(game)
                    if "locked" in m.lower():
                        game.press("^D"); game.press(step)
                    continue
            if h in [(x, y) for (x, y) in down] or True:
                before = game.obs.status["dungeon-level"].text
                try:
                    if down == [] or lib.bfs(game, lambda x, y: lib.at(game, x, y) == ">") is None:
                        pass
                except Exception:
                    pass
            step = lib.bfs(game, lambda x, y: frontier(game, x, y))
            if step is None:
                if not exhausted and stairs:
                    exhausted = True
                    print("level exhausted at XL", xl)
                    continue
                print("no frontier; searching")
                for _ in range(8):
                    lib.clear(game)
                    if adjacent_hostile(game):
                        break
                    game.press("s")
                visited.clear()
                continue
            game.press(step)
            m = msgs(game)
            if "locked" in m.lower():
                game.press("^D"); game.press(step)
            if lastpos == h:
                stuck += 1
                if stuck > 1 and stuck % 2 == 0:
                    game.press("F")
                    game.press(step)
                if stuck > 8:
                    lib.clear(game)
                    game.keys("s" * 3)
                    visited.add((h[0] + lib.DIRS[step][0], h[1] + lib.DIRS[step][1]))
                    stuck = 0
            lastpos = h
    except GameOver:
        print("GAME OVER; last msgs:", ring)
    except InvalidAction as e:
        print("invalid", e)
