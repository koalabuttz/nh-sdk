from nhsdk import Game
from lib import clear, inventory, new_msgs


def main(game: Game) -> None:
    g = game
    clear(g)
    for letter, text in inventory(g):
        if "unpaid" in text:
            cur = g.log.cursor
            g.press("d")
            g.press(letter)
            clear(g)
            print(letter, text, new_msgs(g, cur))
    print(inventory(g))
    print(g.screen())
