"""Inventory and map at the start. Free actions only."""

from nhsdk import Game, MenuNeed, settle


def main(game: Game) -> None:
    need = game.need
    if isinstance(need, MenuNeed):
        print("MENU", need.mode, [r.text for r in game.menu_rows()])
        game.cancel()
    settle(game)
    print("at_command", game.at_command, game.need)
    print(game.screen())
