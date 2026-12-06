"""Create a human lawful female Valkyrie."""
from nhsdk import AckNeed, Game, MenuNeed, YnNeed, settle


def main(game: Game) -> None:
    for _ in range(40):
        need = game.need
        if need is None or game.at_command:
            break
        if isinstance(need, YnNeed):
            print("YN:", need)
            if "Shall I pick" in str(need):
                game.press("n")
            else:
                game.press("y")
        elif isinstance(need, MenuNeed):
            rows = [r.text for r in game.menu_rows()]
            print("MENU:", rows)
            joined = " ".join(rows[1:])
            if "a Valkyrie" in joined:
                game.select("Valkyrie")
            elif "tutorial" in joined.lower():
                game.select("No, just start play")
            elif "Yes; start game" in joined:
                game.select("Yes; start game")
            elif "human" in joined.lower() and "dwarf" in joined.lower():
                game.select("human")
            elif "lawful" in joined.lower():
                game.select("lawful")
            elif "female" in joined.lower():
                game.select("female")
            else:
                print("unknown menu")
                break
        elif isinstance(need, AckNeed):
            game.ack()
        else:
            print("other need", need)
            break
    settle(game)
    print(game.screen())
