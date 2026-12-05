"""Debug: does a plain search pass a turn here? Print conditions and the raw need."""

from nhsdk import Game
from lib import msgs, turn, hero_pos


def main(game: Game) -> None:
    o = game.obs
    print("conditions", [c.text for c in o.conditions])
    print("need", game.need, "cursor", o.cursor, "seq", o.seq)
    print("history tail", [m.text for m in o.history][-4:])
    print("cell W", repr(o.cell(41, 11).char), o.cell(41, 11).color)
    game.press("s")
    print("after s: turn", turn(game), "seq", game.obs.seq, "need", game.need, "msgs", msgs(game)[:200])
    game.press("s")
    print("after s2: turn", turn(game), "seq", game.obs.seq, "hero", hero_pos(game))
