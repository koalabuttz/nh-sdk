"""hk4: compare cursor and '@' glyphs around one move."""

from nhsdk import Game


def main(game: Game) -> None:
    print("A cursor", game.obs.cursor, "ats", game.obs.find("@"), "turn", game.obs.status_text("time"))
    game.press("k")
    print("B cursor", game.obs.cursor, "ats", game.obs.find("@"), "turn", game.obs.status_text("time"), [m.text for m in game.obs.messages])
    print("row", game.obs.rows()[game.obs.cursor[1]] if game.obs.cursor else None)
