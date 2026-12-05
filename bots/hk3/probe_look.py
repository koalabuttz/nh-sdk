"""hk3 probe: farlook at the first adjacent monster."""

from nhsdk import Game, PositionNeed, MenuNeed

from lib import adjacent_monsters, hero, settle


def main(game: Game) -> None:
    settle(game)
    pos = hero(game)
    mons = adjacent_monsters(game, pos)
    print("hero", pos, "adjacent", mons)
    if not mons:
        return
    m = mons[0]
    game.press(";")
    need = game.need
    print("after ;:", need)
    if isinstance(need, PositionNeed):
        game.position(m[0], m[1])
        print("after position:", game.need)
    elif isinstance(need, MenuNeed):
        print("menu text:", repr(game.text()))
        game.cancel()
    for msg in game.obs.messages:
        print("  msg:", msg.text)
    settle(game)
