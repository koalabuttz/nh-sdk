from nhsdk import Game, settle

def main(game: Game) -> None:
    game.press("n")
    for t in ["Valkyrie", "human", "lawful", "Yes; start game"]:
        game.select(t)
    settle(game) if game.need.__class__.__name__ == "AckNeed" else None
    game.select("No, just start play")
    settle(game)
    print(game.screen())
