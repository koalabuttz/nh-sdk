"""hk2: character creation. Run with: nhsdk run hk2 bots/hk2/create.py"""

from nhsdk import Game, KeyNeed, YnNeed, MenuNeed, AckNeed, LineNeed


def main(game: Game) -> None:
    for _ in range(40):
        need = game.need
        if need is None:
            print("episode closed")
            return
        if isinstance(need, KeyNeed) and need.kind == "command":
            print("reached command prompt")
            print(game.screen())
            return
        if isinstance(need, YnNeed):
            if "pick" in (need.prompt or ""):
                game.press("n")
            else:
                game.press("y")
            continue
        if isinstance(need, AckNeed):
            print("ACK:", game.text()[:300].replace("\n", " | "))
            game.ack()
            continue
        if isinstance(need, MenuNeed):
            rows = game.menu_rows()
            text = game.text()
            print("MENU:", text.replace("\n", " | ")[:600])
            # Prefer: Valkyrie role, human/dwarf race, neutral, female; "No, just start play" tutorial.
            chosen = None
            for r in rows:
                if not r.selectable:
                    continue
                t = r.text.lower()
                if "no, just start play" in t:
                    chosen = r
                    break
                if t.startswith("valkyrie") or "valkyrie" in t:
                    chosen = r
                    break
                if "dwarf" in t and chosen is None:
                    pass
                if "neutral" in t and "is this ok" not in t:
                    pass
            if chosen is None:
                for r in rows:
                    if r.selectable and ("is this ok" in r.text.lower() or r.text.lower().startswith("y")):
                        chosen = r
                        break
            if chosen is None:
                selectable = [r for r in rows if r.selectable]
                chosen = selectable[0]
            print("choose:", chosen.text)
            game.select([chosen])
            continue
        if isinstance(need, LineNeed):
            game.type("Agent")
            continue
        print("unhandled:", need)
        return
    print("gave up")
