"""schk1: first script. Run with: nhsdk run schk1 bots/schk1/script.py"""

from nhsdk import Game


def main(game: Game) -> None:
    # The last line of the screen says what the game is waiting for and
    # which call answers it.  After any action, game.last says what it did
    # (time taken, movement, messages); helpers such as settle(game) and
    # travel(game, x, y) return a Result that says why they stopped.
    print(game.screen())
