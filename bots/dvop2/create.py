"""Create a human lawful female Valkyrie, skip tutorial."""

from nhsdk import AckNeed, Game, MenuNeed, YnNeed, settle


def main(game: Game) -> None:
    for _ in range(40):
        need = game.need
        if need is None:
            print("closed")
            return
        if game.at_command:
            break
        if isinstance(need, YnNeed):
            print("YN:", need)
            game.press("n")
        elif isinstance(need, MenuNeed):
            labels = [r.text for r in game.menu_rows() if r.selectable]
            print("MENU:", labels)
            joined = " ".join(labels).lower()
            done = False
            for want in ("No, just start play", "Yes; start game", "Valkyrie",
                         "human", "female", "lawful"):
                if want.lower() in joined:
                    game.select(want)
                    done = True
                    break
            if not done:
                print("unknown menu")
                return
        elif isinstance(need, AckNeed):
            game.ack()
        else:
            print("other", need)
            return
    settle(game)
    print(game.screen())
