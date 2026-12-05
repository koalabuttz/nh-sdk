from nhsdk import Game, MenuNeed, AckNeed, YnNeed
WANT = ("Valkyrie", "human", "female", "neutral", "Yes; start", "No, just")
def main(game: Game) -> None:
    if isinstance(game.need, YnNeed):
        game.press("n")
    for _ in range(12):
        n = game.need
        if isinstance(n, MenuNeed):
            rows = game.menu_rows()
            pick = next((r for r in rows if r.selectable and any(r.text.startswith(w) or r.text.endswith(w) or (w in ("Valkyrie",) and w in r.text) for w in WANT)), None)
            if pick is None:
                print([r.text for r in rows]); return
            game.select([pick])
        elif isinstance(n, AckNeed):
            game.ack()
        else:
            break
    print(game.screen())
