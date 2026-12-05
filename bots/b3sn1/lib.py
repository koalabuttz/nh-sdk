from __future__ import annotations
from collections import deque
import json, os
from nhsdk import Game, settle, travel, travel_to, Fact

DIRS = {(-1,0):"h",(1,0):"l",(0,-1):"k",(0,1):"j",(-1,-1):"y",(1,-1):"u",(-1,1):"b",(1,1):"n"}
WALK = set(".#<>_{+'^") 

def hero(game: Game) -> tuple[int, int]:
    h = game.obs.hero
    if h is None and game.obs.cursor is not None:
        h = (game.obs.cursor[0], game.obs.cursor[1])
    if h is None:
        for k in "kjhlyubn":
            game.press(k)
            if not game.at_command: settle(game)
            h = game.obs.hero
            if h is not None: break
    assert h is not None
    return h


def monsters(game: Game) -> list[tuple[int,int]]:
    rows = game.obs.rows()
    hx, hy = hero(game)
    out: list[tuple[int, int]] = []
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if (x, y) == (hx, hy): continue
            if ch.isalpha() or ch in "&@':;":
                if ch == "'" : continue
                f = game.obs.fact(x, y)
                if Fact.PET in f or Fact.STATUE in f: continue
                out.append((x, y))
    return out

def adjacent_hostile(game: Game) -> tuple[int, int] | None:
    hx, hy = hero(game)
    for (x, y) in monsters(game):
        if max(abs(x-hx), abs(y-hy)) == 1:
            return (x, y)
    return None

VIS: set[tuple[int, int]] = set()
VF = "bots/b3sn1/visited.json"

def load_vis(depth: int) -> set[tuple[int, int]]:
    if not os.path.exists(VF): return set()
    d = json.load(open(VF))
    return {(a, b) for a, b in d.get(str(depth), [])}

def save_vis(depth: int, v: set[tuple[int, int]]) -> None:
    d = json.load(open(VF)) if os.path.exists(VF) else {}
    d[str(depth)] = [list(p) for p in v]
    json.dump(d, open(VF, "w"))

def isdoor(game: Game, x: int, y: int) -> bool:
    c = game.obs.rows()[y][x]
    return c == "+" or (c in "-|" and game.obs.cell(x, y).color == "brown")

def frontier(game: Game) -> tuple[list[tuple[int, int]], dict[tuple[int, int], tuple[int, int] | None]]:
    rows = game.obs.rows()
    hx, hy = hero(game)
    H = len(rows); W = len(rows[0])
    seen: dict[tuple[int, int], tuple[int, int] | None] = {(hx,hy):None}
    q = deque([(hx,hy)])
    res: list[tuple[int, int]] = []
    while q:
        x, y = q.popleft()
        unk = False
        for dx in (-1,0,1):
            for dy in (-1,0,1):
                nx, ny = x+dx, y+dy
                if 0<=nx<W and 1<=ny<H and rows[ny][nx] == " ":
                    unk = True
        if unk and (x,y) not in VIS: res.append((x,y))
        for dx in (-1,0,1):
            for dy in (-1,0,1):
                nx, ny = x+dx, y+dy
                if (nx,ny) in seen or not (0<=nx<W and 0<=ny<H): continue
                c = rows[ny][nx]
                if c in WALK or isdoor(game, nx, ny) or c == "@" or c.isalpha() or c in "$%)[]=!?/*(\"0":
                    if dx and dy and (isdoor(game, x, y) or isdoor(game, nx, ny)): continue
                    seen[(nx,ny)] = (x,y); q.append((nx,ny))
    return res, seen

def fight(game: Game, n: int = 30) -> bool:
    fought = False
    for _ in range(n):
        m = adjacent_hostile(game)
        if not m: break
        hx, hy = hero(game)
        d = DIRS[(m[0]-hx, m[1]-hy)]
        game.keys(d, stop_at_prompt=True)
        if not game.at_command:
            print("prompt while fighting:", game.need)
            game.press("n") if game.need.__class__.__name__=="YnNeed" else settle(game)
            break
        fought = True
    return fought

def explore(game: Game, steps: int = 40, stop_on_down: bool = True) -> str:
    global VIS
    depth = game.obs.stats.depth or 0
    VIS = load_vis(depth)
    try:
        return _explore(game, steps, stop_on_down)
    finally:
        save_vis(depth, VIS)

def _explore(game: Game, steps: int, stop_on_down: bool) -> str:
    for i in range(steps):
        VIS.add(hero(game))
        if not game.at_command and "vapor" in str(game.need):
            game.press("y")
        if not game.at_command:
            r = settle(game)
            if not r.ok: print("PROMPT", r); return "prompt"
        fight(game)
        hx, hy = hero(game)
        rws = game.obs.rows()
        for (dx, dy), k in (((0,1),"j"),((0,-1),"k"),((1,0),"l"),((-1,0),"h")):
            if rws[hy+dy][hx+dx] == "+":
                game.press("o"); game.press(k)
                msg = " ".join(m.text for m in game.log.last(3))
                print("door:", msg)
                if "locked" in msg:
                    game.press("^D"); game.press(k)
                    print("kick:", " ".join(m.text for m in game.log.last(2)))
                if not game.at_command: settle(game)
                break
        hp, mx = game.obs.stats.hp or 0, game.obs.stats.hp_max or 1
        if hp * 3 < mx: return "lowhp"
        if game.obs.stats.hunger in ("Weak", "Fainting", "Fainted"): return "hungry"
        if stop_on_down and ">" in "".join(game.obs.rows()): return "seen>"
        fr, seen = frontier(game)
        if not fr: return "nofrontier"
        rr = game.obs.rows()
        fr.sort(key=lambda p: (rr[p[1]][p[0]] == "#", abs(p[0]-hero(game)[0])+abs(p[1]-hero(game)[1])))
        w = walk_to(game, fr[0][0], fr[0][1], 25)
        if w == "prompt": return "prompt"
        if w in ("blocked", "nopath"): VIS.add(fr[0])
        continue
        r = travel(game, fr[0][0], fr[0][1])
        if r.reason in ("no_progress",):
            # mark unreachable by searching? just try next one
            for p in fr[1:4]:
                r = travel(game, p[0], p[1])
                if r.reason != "no_progress": break
            else:
                return "stuck"
    return "steps"


def path_to(game: Game, tx: int, ty: int) -> list[tuple[int, int]] | None:
    fr, seen = frontier(game)
    if (tx, ty) not in seen: return None
    out: list[tuple[int, int]] = []
    cur: tuple[int, int] | None = (tx, ty)
    while cur is not None:
        out.append(cur)
        cur = seen[cur]
    out.reverse()
    return out[1:]

def walk_to(game: Game, tx: int, ty: int, maxsteps: int = 60) -> str:
    for _ in range(maxsteps):
        if not game.at_command:
            if "vapor" in str(game.need): game.press("y")
            r = settle(game)
            if not r.ok: return "prompt"
        if fight(game): continue
        hx, hy = hero(game)
        if (hx, hy) == (tx, ty): return "arrived"
        p = path_to(game, tx, ty)
        if not p: return "nopath"
        nx, ny = p[0]
        VIS.add((hx, hy))
        game.press(DIRS[(nx-hx, ny-hy)])
        if game.last is not None and game.last.quiet:
            ddx, ddy = nx-hx, ny-hy
            if ddx and ddy:
                for (ax, ay) in ((ddx, 0), (0, ddy)):
                    game.press(DIRS[(ax, ay)])
                    if game.last is not None and not game.last.quiet: break
                else:
                    return "blocked"
                continue
            return "blocked"
    return "steps"


def deadends(game: Game) -> list[tuple[int, int]]:
    fr, seen = frontier(game)
    rows = game.obs.rows()
    out: list[tuple[int, int]] = []
    for (x, y) in seen:
        if rows[y][x] != "#": continue
        n = 0
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if (dx or dy) and (x+dx, y+dy) in seen: n += 1
        if n <= 1: out.append((x, y))
    return out
