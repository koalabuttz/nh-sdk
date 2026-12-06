"""Create a human lawful female Valkyrie and get to the first command."""

from nhsdk import AckNeed, Game, MenuNeed, YnNeed, settle


def main(game: Game) -> None:
    for _ in range(40):
        need = game.need
        if need is None or game.at_command:
            break
        if isinstance(need, YnNeed):
            p = need.prompt
            if "Shall I pick" in p:
                game.press("n")
            else:
                print("yn?", p)
                game.press("y")
        elif isinstance(need, MenuNeed):
            text = " ".join(r.text for r in game.menu_rows() if r.selectable)
            if "Valkyrie" in text:
                game.select("Valkyrie")
            elif "human" in text.lower() and "dwarf" in text.lower():
                game.select("human")
            elif "female" in text.lower():
                game.select("female")
            elif "lawful" in text.lower():
                game.select("lawful")
            elif "start game" in text:
                game.select("Yes; start game")
            elif "tutorial" in text.lower():
                game.select("No, just start play")
            else:
                print("menu?", text)
                return
        elif isinstance(need, AckNeed):
            game.ack()
        else:
            print("need?", need)
            return
    settle(game)
    print(game.screen())
