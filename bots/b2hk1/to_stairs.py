"""Step onto the item-covered downstairs and descend. Target found by search for '('."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nhsdk import Game
from lib import travel, me, settle, cell, find_char

def main(game: Game) -> None:
    game.press("j")
    settle(game)
    print("me", me(game), "dlvl", game.obs.status_text("dungeon-level"))
    print("msgs", [m.text for m in game.obs.messages])
    game.press(">")
    settle(game)
    print("after > dlvl", game.obs.status_text("dungeon-level"), "msgs", [m.text for m in game.obs.messages])
