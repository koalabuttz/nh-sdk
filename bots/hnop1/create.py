"""Create a human lawful female Valkyrie, no tutorial."""

from nhsdk import Game, MenuNeed, YnNeed, AckNeed, settle


def main(game: Game) -> None:
    for _ in range(30):
        need = game.need
        if game.at_command:
            break
        if isinstance(need, YnNeed):
            print("YN:", need.prompt)
            if "Shall I pick" in need.prompt:
                game.press("n")
            else:
                game.press("y")
        elif isinstance(need, MenuNeed):
            rows = [r for r in game.menu_rows() if r.selectable]
            texts = [r.text for r in rows]
            print("MENU:", need.menu, texts)
            joined = " ".join(texts).lower()
            if "valkyrie" in joined:
                game.select("Valkyrie")
            elif "human" in joined and "dwarf" in joined:
                game.select("human")
            elif "female" in joined:
                game.select("female")
            elif "lawful" in joined:
                game.select("lawful")
            elif any("start play" in t for t in texts):
                game.select("No, just start play")
            elif any("start game" in t.lower() for t in texts):
                game.select("Yes; start game")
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
    print("OVERVIEW:", overview(game))


def overview(game: Game) -> str:
    game.press("#")
    game.type("overview")
    out = ""
    for _ in range(5):
        if isinstance(game.need, (AckNeed, MenuNeed)):
            out += game.text() + "\n"
            if isinstance(game.need, AckNeed):
                game.ack()
            else:
                game.select([])
        else:
            break
    settle(game)
    return out
