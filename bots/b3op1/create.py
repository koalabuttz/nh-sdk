"""Create a human lawful female Valkyrie."""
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
            print("MENU:", need.menu, rows[:20])
            done = False
            for want in ["Valkyrie", "human", "female", "lawful",
                         "Yes; start game", "No, just start play"]:
                if any(want.lower() in t.lower() for t in rows):
                    try:
                        game.select(want)
                        done = True
                        break
                    except Exception as e:
                        print("select fail", want, e)
            if not done:
                print("no match; stop")
                return
        elif isinstance(need, AckNeed):
            game.ack()
        else:
            print("other need", need)
            return
    settle(game)
    print(game.screen())
