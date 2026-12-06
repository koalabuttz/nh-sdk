from nhsdk import Game, settle


def main(game: Game) -> None:
    game.press("n")
    for t in ["Valkyrie", "human", "lawful"]:
        if game.menu_rows():
            try:
                game.select(t)
            except Exception as e:
                print("ERR", t, e)
    game.select("Yes; start game")
    for _ in range(4):
        if game.menu_rows():
            game.select("No, just start play")
        else:
            settle(game)
    print(game.screen())
