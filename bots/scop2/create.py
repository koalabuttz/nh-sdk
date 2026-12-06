"""Create a human lawful female Valkyrie through the menus."""
from nhsdk import Game, MenuNeed, YnNeed, AckNeed, settle


def main(game: Game) -> None:
    for _ in range(40):
        need = game.need
        if need is None:
            print("closed")
            return
        if game.at_command:
            break
        if isinstance(need, YnNeed):
            print("YN:", need.prompt)
            game.press("n")
        elif isinstance(need, MenuNeed):
            rows = [r.text for r in game.menu_rows() if r.selectable]
            print("MENU:", rows)
            low = " ".join(rows).lower()
            if "valkyrie" in low:
                game.select("Valkyrie")
            elif "human" in low:
                game.select("human")
            elif "female" in low:
                game.select("female")
            elif "lawful" in low:
                game.select("lawful")
            elif "no, just start play" in low:
                game.select("No, just start play")
            elif any(t.lower().startswith("yes") for t in rows):
                yes = [r for r in game.menu_rows() if r.selectable and r.text.lower().startswith("yes")]
                game.select([yes[0]])
            else:
                game.select([])
        elif isinstance(need, AckNeed):
            game.ack()
        else:
            print("other need", need)
            return
    settle(game)
    print(game.screen())
