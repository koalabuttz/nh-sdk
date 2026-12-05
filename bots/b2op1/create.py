from nhsdk import Game, YnNeed, MenuNeed, AckNeed
import os


def main(game: Game) -> None:
    try:
        os.remove(os.path.join(os.path.dirname(os.path.abspath(__file__)), "mem.json"))
    except OSError:
        pass
    game.press("n")
    for _ in range(12):
        need = game.need
        print("NEED", need)
        if isinstance(need, MenuNeed):
            rows = game.menu_rows()
            for r in rows:
                print("  ", r.r, r.key and chr(r.key), r.selectable, r.text)
            want = None
            for r in rows:
                t = r.text.lower()
                if r.selectable and any(w in t for w in ("valkyrie", "human", "female", "lawful", "yes; start", "no, just start")):
                    want = r
                    break
            if want is None or "tutorial" in want.text.lower():
                want = next(r for r in rows if r.selectable)
            print("pick", want.text)
            game.select([want])
        elif isinstance(need, AckNeed):
            print(game.text())
            game.ack()
        elif isinstance(need, YnNeed):
            print(need.prompt)
            break
        else:
            break
    print(game.screen())
