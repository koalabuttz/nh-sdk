"""b3hk4: character creation, human lawful female Valkyrie (answers only; no play)."""

from nhsdk import Game, AckNeed, MenuNeed, YnNeed


WANT = ["Valkyrie", "Human", "Female", "Lawful", "Yes; start game", "No, just start play"]


def main(game: Game) -> None:
    for _ in range(40):
        if game.at_command:
            print("AT COMMAND")
            print(game.screen())
            return
        need = game.need
        if isinstance(need, YnNeed):
            print("YN:", need.prompt)
            game.press("n")
        elif isinstance(need, MenuNeed):
            rows = [r.text for r in game.menu_rows() if r.selectable]
            print("MENU rows:", rows[:12])
            hit = None
            for w in WANT:
                if any(w.lower() in r.lower() for r in rows):
                    hit = w
                    break
            if hit is None:
                print("no wanted row in menu; screen:")
                print(game.screen())
                return
            print("select", hit)
            game.select(hit)
            WANT.remove(hit)
        elif isinstance(need, AckNeed):
            print("ACK:", game.text()[:300])
            game.ack()
        else:
            print("OTHER:", need)
            return
    print(game.screen())
