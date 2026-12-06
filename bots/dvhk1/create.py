"""dvhk1: answer character creation (Valkyrie, human, female, lawful)."""

from nhsdk import Game, AckNeed, MenuNeed, YnNeed


WANTS = ["No, just start play", "Yes; start game", "Valkyrie", "human",
         "female", "lawful"]


def main(game: Game) -> None:
    for _ in range(30):
        need = game.need
        if need is None:
            print("episode closed")
            return
        if game.at_command:
            print("at command prompt")
            return
        if isinstance(need, YnNeed):
            game.press("n")
        elif isinstance(need, AckNeed):
            game.ack()
        elif isinstance(need, MenuNeed):
            rows = [r for r in game.menu_rows() if r.selectable]
            names = [r.text.lower() for r in rows]
            for want in WANTS:
                if any(want.lower() in n for n in names):
                    print("select", want)
                    game.select(want)
                    break
            else:
                print("unknown menu", names)
                game.select([])
        else:
            print("other need", need)
            return
    print(game.screen())
