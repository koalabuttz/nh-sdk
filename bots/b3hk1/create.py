"""b3hk1: create a human lawful female Valkyrie and start play."""

from pathlib import Path

from nhsdk import AckNeed, Game, MenuNeed, YnNeed

# per-character memory of the dive script (prayer turn, gender check): a new character starts clean
for stale in ("state.txt", "state.xinfo"):
    Path(__file__).with_name(stale).unlink(missing_ok=True)

WANT = ["Valkyrie", "Human", "Female", "Lawful", "Yes; start game", "No, just start play"]


def main(game: Game) -> None:
    for _ in range(60):
        if game.closed or game.at_command:
            break
        need = game.need
        if isinstance(need, YnNeed):
            if "pick" in need.prompt:
                game.press("n")
            else:
                print("unexpected yn:", need.prompt)
                game.cancel()
        elif isinstance(need, MenuNeed):
            rows = game.menu_rows()
            picked = False
            for want in WANT:
                for row in rows:
                    if row.selectable and want.lower() in row.text.lower():
                        print("select:", row.text)
                        game.select([row])
                        picked = True
                        break
                if picked:
                    break
            if not picked:
                print("MENU NOT HANDLED:", need.menu, [r.text for r in rows if r.selectable])
                return
        elif isinstance(need, AckNeed):
            print("ACK:", game.text()[:200].replace("\n", " | "))
            game.ack()
        else:
            print("other need:", need)
            return
    print(game.screen())
