"""Create a human lawful female Valkyrie."""
from nhsdk import Game, MenuNeed, YnNeed, AckNeed, settle


def main(game: Game) -> None:
    for _ in range(30):
        need = game.need
        if need is None:
            break
        if game.at_command:
            break
        if isinstance(need, YnNeed):
            print("YN:", need.prompt)
            if "pick" in need.prompt:
                game.press("n")
            else:
                game.press("y")
        elif isinstance(need, MenuNeed):
            rows = [r.text for r in game.menu_rows() if r.selectable]
            print("MENU:", rows)
            for want in ("Valkyrie", "human", "female", "lawful", "Yes; start game",
                         "No, just start play"):
                if any(want.lower() in r.lower() for r in rows):
                    game.select(want)
                    break
            else:
                print("unknown menu")
                return
        elif isinstance(need, AckNeed):
            game.ack()
        else:
            print("other need", need)
            return
    settle(game)
    print(game.screen())
