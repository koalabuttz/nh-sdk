"""Pick Valkyrie and walk the creation menus; decline tutorial."""

from nhsdk import Game, MenuNeed, YnNeed, AckNeed


def main(game: Game) -> None:
    for _ in range(20):
        need = game.need
        if need is None:
            break
        if isinstance(need, YnNeed):
            game.press("n")
        elif isinstance(need, AckNeed):
            print("TEXT:", game.text()[:300])
            game.ack()
        elif isinstance(need, MenuNeed):
            rows = game.menu_rows()
            print("MENU:", need.content[:60], [r.text for r in rows][:12])
            chosen = None
            for r in rows:
                if r.key is not None and chr(r.key) == "v":
                    chosen = r
                if "Valkyrie" in r.text:
                    chosen = r
                if "just start play" in r.text:
                    chosen = r
                if r.text.startswith("Human") or r.text.startswith("Dwarf") and False:
                    chosen = r
            if chosen is None:
                for r in rows:
                    if r.selectable and r.key is not None and chr(r.key) in "ab":
                        chosen = r
                        break
            if chosen is None:
                print("no choice, cancelling")
                game.cancel()
                break
            game.select([chosen])
        else:
            print("other need", need)
            break
    print(game.screen())
