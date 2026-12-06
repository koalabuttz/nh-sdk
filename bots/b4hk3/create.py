"""Create a human lawful female Valkyrie (menus answered by exact row text), then start play."""

from nhsdk import AckNeed, Game, MenuNeed, YnNeed, settle


def main(game: Game) -> None:
    for _ in range(60):
        if game.closed:
            print("closed")
            return
        if game.at_command:
            print("at command prompt")
            print(game.screen())
            return
        need = game.need
        if isinstance(need, YnNeed):
            game.press("n")
            continue
        if isinstance(need, MenuNeed):
            rows = [r.text for r in game.menu_rows()]
            print("menu:", rows)
            for want in ["No, just start play", "Yes; start game", "a Valkyrie",
                         "human", "female", "lawful"]:
                if want in rows:
                    game.select(want)
                    break
            else:
                print("unknown menu")
                return
            continue
        if isinstance(need, AckNeed):
            game.ack()
            continue
        r = settle(game)
        if not r.ok:
            print("stopped:", r.reason)
            print(game.screen())
            return
    print(game.screen())
