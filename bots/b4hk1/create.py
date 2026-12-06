"""b4hk1: character creation. Human lawful female Valkyrie, then play starts."""

import re

from nhsdk import AckNeed, Game, MenuNeed, YnNeed, settle

WANT = [
    r"\bvalkyrie\b",
    r"\bhuman\b",
    r"\bfemale\b",
    r"\blawful\b",
    r"^yes; start",
    r"^no, just start",
]


def main(game: Game) -> None:
    for step in range(40):
        if game.at_command:
            print("at command prompt after", step, "steps")
            break
        need = game.need
        if need is None:
            print("episode closed:", game.ending)
            return
        if isinstance(need, YnNeed) and "Shall I pick" in need.prompt:
            print("step", step, "YnNeed: n")
            game.press("n")
        elif isinstance(need, AckNeed):
            print("step", step, "AckNeed: ack")
            game.ack()
        elif isinstance(need, MenuNeed):
            rows = game.menu_rows()
            hit = None
            for pat in WANT:
                for r in rows:
                    if r.selectable and re.search(pat, r.text.strip(), re.I) and not r.text.lower().startswith('pick'):
                        hit = r
                        break
                if hit is not None:
                    break
            if hit is None:
                print("unknown menu, stopping:", need.menu, [r.text for r in rows])
                return
            print("step", step, "menu pick:", hit.text)
            game.select([hit])
        else:
            print("unexpected need:", need)
            return
    res = settle(game)
    print(res.reason, game.obs.stats.hp, game.obs.stats.hp_max, game.obs.hero)
    print(game.screen())
