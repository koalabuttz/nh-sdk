import sys
from nhsdk import Game, GameOver
from lib import *

PET = "f"
STEPS = 250
TRIED: set[tuple[int, int]] = set()
DL0 = [0]
ATT: dict[tuple[int, int], int] = {}


def main(game: Game) -> None:
    clear(game)
    DL0[0] = dlvl(game)
    try:
        for i in range(STEPS):
            h, hm = hp(game)
            if h * 3 < hm:
                print("LOW HP", h, hm)
                break
            if hunger(game).strip() in ("Weak", "Fainting", "Fainted"):
                print("praying at", game.obs.status_text("time"))
                pray(game)
                print(game.obs.messages)
                continue
            if fight_adjacent(game, PET):
                continue
            st = game.obs.find(">")
            if not st:
                game.press(">")
                if dlvl(game) != DL0[0]:
                    print("DESCENDED", dlvl(game)); DL0[0] = dlvl(game); TRIED.clear(); ATT.clear(); continue
            if st:
                x, y = st[0]
                if hero(game) == (x, y):
                    game.press(">")
                    print("DESCENDED", dlvl(game)); DL0[0] = dlvl(game); TRIED.clear(); ATT.clear()
                    continue
                travel(game, x, y)
                if hero(game) != (x, y):
                    game.press("s")  # something interrupted
                continue
            TRIED.add(hero(game))
            fr = [p for p in frontier(game) if p not in TRIED and not (34 <= p[0] <= 41 and 7 <= p[1] <= 16) and ATT.get(p, 0) < 4]
            if not fr:
                game.keys("10s")
                TRIED.clear(); ATT.clear()
                continue
            x, y = fr[0]
            ATT[(x, y)] = ATT.get((x, y), 0) + 1
            before = hero(game)
            hx, hy = hero(game)
            k = dirkey(x - hx, y - hy)
            if k is not None:
                game.press(k)
            else:
                travel(game, x, y)
            clear(game)
            if hero(game) == before:
                game.press("s")
    except GameOver:
        print("GAME OVER")
        return
    show(game)
