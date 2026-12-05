from nhsdk import Game, YnNeed, MenuNeed, AckNeed


def main(game: Game) -> None:
    game.press("n")
    for _ in range(3):
        need = game.need
        print("NEED:", need)
        if isinstance(need, MenuNeed):
            print(game.text())
            break
        if isinstance(need, AckNeed):
            print(game.text())
            break
