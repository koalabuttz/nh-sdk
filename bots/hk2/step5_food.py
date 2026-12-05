"""Step 5: walk to the nearest '%' on screen and pick it up (',')."""

from nhsdk import AckNeed, Game, KeyNeed, MenuNeed, YnNeed

from lib import find_char, hero_pos, travel


def main(game: Game) -> None:
    obs = game.obs
    spot = find_char(obs, "%")
    print("food glyph at", spot, "hero", hero_pos(obs))
    if spot is None or not isinstance(game.need, KeyNeed):
        return
    travel(game, *spot)
    if hero_pos(game.obs) != spot:
        print("did not reach", spot, "hero at", hero_pos(game.obs))
        return
    game.press(",")
    for _ in range(6):
        need = game.need
        if isinstance(need, MenuNeed):
            print("pickup menu:\n" + game.text())
            rows = [r for r in game.menu_rows() if r.selectable]
            game.select(rows[:1])
        elif isinstance(need, YnNeed):
            game.press("n")
        elif isinstance(need, AckNeed):
            game.ack()
        else:
            break
    print(game.screen())
