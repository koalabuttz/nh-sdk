from nhsdk import Game, settle, AckNeed, MenuNeed


def main(game: Game) -> None:
    game.press("n")
    for _ in range(12):
        n = game.need
        print(type(n).__name__)
        if isinstance(n, MenuNeed):
            rows = [str(r) for r in game.menu_rows()]
            print(rows[:12])
            txt = " ".join(rows)
            for want in ["Valkyrie", "human", "female", "lawful", "No, just start play", "Yes; start game"]:
                try:
                    game.select(want)
                    print("selected", want)
                    break
                except Exception as e:
                    continue
        elif isinstance(n, AckNeed):
            game.ack()
        else:
            break
    print(game.screen())
