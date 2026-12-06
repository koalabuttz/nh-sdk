from nhsdk import Game, settle, MenuNeed, YnNeed, AckNeed


def main(game: Game) -> None:
    want = ["Yes; start game", "No, just start play", "Valkyrie", "human", "female", "lawful"]
    for _ in range(15):
        n = game.need
        if isinstance(n, YnNeed):
            game.press("n")
        elif isinstance(n, MenuNeed):
            texts = [r.text for r in game.menu_rows() if r.selectable]
            for w in want:
                if any(w.lower() in t.lower() for t in texts):
                    game.select(w)
                    break
            else:
                print("no match", texts)
                return
        elif isinstance(n, AckNeed):
            game.ack()
        else:
            break
    print(settle(game))
    print(game.screen())
