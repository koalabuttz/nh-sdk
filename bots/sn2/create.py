from nhsdk import Game
from lib import pick, show


def main(game: Game) -> None:
    pick(game, "y")
    show(game)
    while game.need is not None and game.need.kind in ("ack", "menu"):
        t = game.text()
        if "tutorial" in t.lower():
            for r in game.menu_rows():
                if r.text.startswith("No"):
                    game.select([r])
        elif game.need.kind == "ack":
            game.ack()
        else:
            break
        show(game)
