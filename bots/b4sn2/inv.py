# mypy: ignore-errors
from nhsdk import Game, settle, YnNeed
def main(game: Game) -> None:
    game.press("i")
    rows=[(r.key, r.text) for r in game.menu_rows() if r.selectable]
    game.cancel()
    print(rows)
    for k,t in rows:
        if any(w in t for w in ("chest","bolts","scimitar","lock pick")):
            game.press("d"); game.press(chr(k))
            while isinstance(game.need, YnNeed):
                print(game.screen().splitlines()[-1]); game.press("y")
            settle(game)
    print(game.screen())
