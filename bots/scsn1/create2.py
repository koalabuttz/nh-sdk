from nhsdk import Game, settle


def main(game: Game) -> None:
    for i in range(6):
        print(game.need)
        n = type(game.need).__name__
        if n == "MenuNeed":
            rows = [str(r) for r in game.menu_rows()]
            print(rows[:6])
            if any("Yes; start" in r for r in rows):
                game.select("Yes; start game")
            elif any("No, just start" in r for r in rows):
                game.select("No, just start play")
            else:
                break
        elif n == "AckNeed":
            game.ack()
        else:
            break
    print(game.screen())
