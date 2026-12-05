"""hk2: eat a food ration now (hunger is Fainting). Run with: nhsdk run hk2 bots/hk2/eat.py"""

from nhsdk import Game, KeyNeed, YnNeed
from lib import handle_prompts


def main(game: Game) -> None:
    handle_prompts(game)
    print("hunger:", game.obs.status_text("hunger"))
    game.press("e")
    print("need:", game.need)
    if isinstance(game.need, YnNeed):
        print("choices:", game.need.choices, game.need.prompt)
        game.press("d")
    handle_prompts(game)
    print("msgs:", [m.text for m in game.obs.messages][-4:])
    print("hunger now:", game.obs.status_text("hunger"))
