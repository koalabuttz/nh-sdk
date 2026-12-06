"""b4hk4: create a human lawful female Valkyrie, answering the menus by hand."""

from nhsdk import Game, AckNeed, MenuNeed, YnNeed, settle


def main(game: Game) -> None:
    for _ in range(40):
        need = game.need
        if game.at_command:
            print("at command prompt; character ready")
            print(game.screen())
            return
        if isinstance(need, YnNeed) and "pick" in need.prompt.lower():
            game.press("n")
        elif isinstance(need, MenuNeed):
            text = (need.menu + " " + need.content).lower()
            rows = [r.text for r in game.menu_rows()]
            print("menu:", need.menu[:60], rows[:12])
            if any(r.strip() == "a Valkyrie" for r in rows):
                game.select("a Valkyrie")
            elif any(r.strip() == "human" for r in rows):
                game.select("human")
            elif any(r.strip() == "female" for r in rows):
                game.select("female")
            elif any(r.strip() == "lawful" for r in rows):
                game.select("lawful")
            elif any("No, just start play" in r for r in rows):
                game.select("No, just start play")
            elif any("start game" in r.lower() for r in rows):
                game.select("Yes; start game")
            else:
                print("unhandled menu, stopping")
                print(game.screen())
                return
        elif isinstance(need, AckNeed):
            game.ack()
        elif isinstance(need, YnNeed):
            print("unhandled yes/no:", need)
            return
        else:
            r = settle(game)
            if not r.ok:
                print("settle stopped:", r.reason)
                print(game.screen())
                return
    print(game.screen())
