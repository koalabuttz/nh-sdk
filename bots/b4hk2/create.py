"""Character creation: human lawful female Valkyrie. Menus are matched by their rows."""

from nhsdk import AckNeed, Game, MenuNeed, YnNeed


def main(game: Game) -> None:
    for _ in range(40):
        need = game.need
        if need is None or game.at_command:
            break
        if isinstance(need, YnNeed):
            game.press("n")
        elif isinstance(need, AckNeed):
            game.ack()
        elif isinstance(need, MenuNeed):
            rows = [r.text for r in game.menu_rows()]
            joined = "\n".join(rows)
            if "Do you want a tutorial" in joined or "No, just start play" in joined:
                game.select("No, just start play")
            elif "Is this ok" in joined or "Yes; start game" in joined:
                game.select("Yes; start game")
            elif "<role>" in joined:
                game.select("Valkyrie")
            elif "<race>" in joined:
                game.select("human")
            elif "<gender>" in joined or "Lawful" in joined:
                game.select("female")
            elif "<alignment>" in joined:
                game.select("lawful")
            else:
                print("UNKNOWN MENU", rows)
                break
        else:
            print("OTHER", need)
            break
    print(game.screen())
