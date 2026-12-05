"""Finish a Valkyrie creation: human, lawful, start play, decline tutorial.

Only selectable menu rows are considered; headers that contain the same
words (for example 'Valkyrie <race> female <alignment>') are skipped.
"""

from nhsdk import AckNeed, Game, MenuNeed, YnNeed

PREFER = ["Valkyrie", "human", "lawful", "Yes; start game", "No, just start play"]


def main(game: Game) -> None:
    for _ in range(20):
        need = game.need
        if need is None:
            break
        if isinstance(need, AckNeed):
            game.ack()
        elif isinstance(need, MenuNeed):
            rows = [r for r in game.menu_rows() if r.selectable]
            pick = None
            for want in PREFER:
                for r in rows:
                    if want in r.text:
                        pick = r
                        break
                if pick is not None:
                    break
            if pick is None:
                print("no pick for", [r.text for r in rows])
                game.cancel()
                break
            print("pick", pick.text)
            game.select([pick])
        elif isinstance(need, YnNeed):
            game.press("n")
        else:
            print("other", need)
            break
    print(game.screen())
