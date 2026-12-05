from nhsdk import Game, MenuNeed, AckNeed


def main(game: Game) -> None:
    game.press("n")
    for _ in range(15):
        n = game.need
        if isinstance(n, MenuNeed):
            rows = game.menu_rows()
            txt = [(r.key, r.text) for r in rows]
            print(txt)
            sel = [r for r in rows if r.selectable and r.key is not None]
            title = " ".join(r.text for r in rows[:1])
            pick = None
            for want in ("Valkyrie", "human", "Human", "female", "lawful", "neutral", "No, just", "Yes, ok", "Yes"):
                for r in sel:
                    if want in r.text:
                        pick = r
                        break
                if pick:
                    break
            if pick is None and sel:
                pick = sel[0]
            print("pick", pick.text if pick else None)
            game.select([pick] if pick else [])
        elif isinstance(n, AckNeed):
            print(game.text())
            game.ack()
        else:
            break
    print(game.screen())
