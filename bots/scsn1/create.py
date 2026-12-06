from nhsdk import Game


def main(game: Game) -> None:
    game.press("n")
    want = ["Valkyrie", "human", "lawful", "Yes; start game", "No, just start play"]
    for _ in range(12):
        n = type(game.need).__name__
        if n == "MenuNeed":
            rows = [r.text for r in game.menu_rows() if r.selectable]
            for w in want:
                if any(w.lower() in t.lower() for t in rows):
                    game.select(w)
                    break
            else:
                print("no match", rows)
                return
        elif n == "AckNeed":
            game.ack()
        else:
            break
    print(game.screen())
