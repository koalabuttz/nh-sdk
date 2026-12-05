from nhsdk import Game, settle, travel_to
def main(game: Game) -> None:
    r = travel_to(game, "<"); print(r.reason)
    if r.reason == "arrived": game.press("<")
    print(game.screen())
