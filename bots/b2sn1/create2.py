from nhsdk import Game, MenuNeed, AckNeed
def main(game: Game) -> None:
    for _ in range(8):
        n = game.need
        if isinstance(n, MenuNeed):
            rows = game.menu_rows()
            pick = next((r for r in rows if r.selectable and (r.text.startswith("Yes; start") or r.text.startswith("No, just"))), None)
            if pick is None: print([r.text for r in rows]); return
            game.select([pick])
        elif isinstance(n, AckNeed):
            game.ack()
        else: break
    print(game.screen())
