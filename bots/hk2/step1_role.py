"""Step 1: finish creation as a neutral male human Wizard, declining the tutorial.

Each menu gets an ordered preference list; if nothing matches, it stops and
selects nothing (the tutorial prompt's first row would end the episode).
"""

from nhsdk import AckNeed, Game, MenuNeed, YnNeed

from lib import pick_first

PREFS = [
    ["Wizard"],
    ["human"],
    ["male"],
    ["neutral"],
    ["Yes; start game"],
    ["No, just start play"],
]


def main(game: Game) -> None:
    i = 0
    for _ in range(12):
        need = game.need
        if need is None:
            print("closed:", game.closed)
            return
        if isinstance(need, YnNeed):
            game.press("n")
        elif isinstance(need, MenuNeed):
            hit = None
            for group in PREFS:
                hit = pick_first(game, group)
                if hit:
                    break
            if hit is None:
                print("MENU with no expected row; stopping:\n" + game.text())
                return
            print("picked", hit)
            i += 1
        elif isinstance(need, AckNeed):
            game.ack()
        else:
            print(game.screen())
            return
    print(game.screen())
