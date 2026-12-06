from nhsdk import Game, MenuNeed, AckNeed


def main(game: Game) -> None:
    if game.need.__class__.__name__ == "YnNeed":
        game.press("n")
    want = ["Valkyrie", "human", "female", "lawful", "No, just start play", "Yes; start game"]
    for _ in range(12):
        need = game.need
        if isinstance(need, MenuNeed):
            rows = [str(r) for r in game.menu_rows()]
            print(rows)
            for w in want:
                try:
                    game.select(w)
                    break
                except Exception:
                    continue
            else:
                print("no match")
                return
        elif isinstance(need, AckNeed):
            game.ack()
        else:
            print(need)
            break
    print(game.screen())
