"""b3hk1: drop unpaid items back in the shop, then pay what is owed."""

import re

from nhsdk import Game, MenuNeed, YnNeed, settle


def main(game: Game) -> None:
    m = game.mark()
    game.press("i")
    unpaid: list[str] = []
    if isinstance(game.need, MenuNeed):
        for row in game.menu_rows():
            print("  inv:", row.text)
            found = re.match(r"^([a-zA-Z]) - .*unpaid", row.text)
            if found:
                unpaid.append(found.group(1))
    game.cancel()
    settle(game)
    for letter in unpaid:
        m = game.mark()
        game.press("d")
        if isinstance(game.need, YnNeed):
            game.press(letter)
        settle(game)
        print("  drop", letter, [x.text for x in game.since(m).messages][:3])
    m = game.mark()
    game.press("p")
    for _ in range(3):
        if isinstance(game.need, YnNeed):
            print("  pay prompt:", game.need.prompt)
            game.press("y")
        elif not game.at_command:
            game.cancel()
    settle(game)
    print("  pay:", [x.text for x in game.since(m).messages][:3], "gold", game.obs.stats.gold)
