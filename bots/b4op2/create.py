"""Create a human lawful female Valkyrie."""
from nhsdk import Game, MenuNeed, YnNeed, AckNeed, settle


def main(game: Game) -> None:
    for _ in range(30):
        need = game.need
        if need is None or game.at_command:
            break
        if isinstance(need, YnNeed):
            print("YN:", need.prompt)
            if "Shall I pick" in need.prompt:
                game.press("n")
            else:
                game.press("y")
        elif isinstance(need, MenuNeed):
            rows = [r.text for r in game.menu_rows() if r.selectable]
            print("MENU:", rows)
            joined = " | ".join(rows).lower()
            if "valkyrie" in joined:
                game.select("Valkyrie")
            elif "human" in joined:
                game.select("human")
            elif "female" in joined:
                game.select("female")
            elif "lawful" in joined:
                game.select("lawful")
            elif "tutorial" in joined or "just start play" in joined:
                game.select("No, just start play")
            elif any("start game" in r.lower() for r in rows):
                game.select("Yes; start game")
            else:
                print("unknown menu"); break
        elif isinstance(need, AckNeed):
            game.ack()
        else:
            print("other need", need); break
    settle(game)
    print(game.screen())
