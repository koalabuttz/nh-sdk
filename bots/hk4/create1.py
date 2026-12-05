from nhsdk import Game, KeyNeed, YnNeed, MenuNeed, AckNeed, LineNeed


def main(game: Game) -> None:
    if isinstance(game.need, YnNeed):
        game.press("n")
    for _ in range(12):
        need = game.need
        if need is None:
            break
        print(type(need).__name__, getattr(need, "prompt", ""))
        if isinstance(need, MenuNeed):
            rows = game.menu_rows()
            for r in rows[:40]:
                print("  ", r)
            break
        if isinstance(need, AckNeed):
            print(game.text()[:500])
            break
        break
    print(game.screen())
