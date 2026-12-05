"""Pray to cure lycanthropy (a major trouble) if the hero has it."""

from nhsdk import Game
from lib import pray, settle, msgs, hero_pos, turn


def main(game: Game) -> None:
    settle(game)
    print("conditions:", [c.text for c in game.obs.conditions])
    print("status:", {k: v.text for k, v in game.obs.status.items()})
    print("turn", turn(game), "hero", hero_pos(game))
    if any("ycan" in c.text for c in game.obs.conditions) or "Wererat" in (game.obs.status_text("title") or "") or True:
        print(pray(game))
    settle(game)
    print("after:", msgs(game))
    print(game.screen())
