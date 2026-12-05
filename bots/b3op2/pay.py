from nhsdk import Game, YnNeed
from lib import clear, new_msgs, capture


def main(game: Game) -> None:
    g = game
    clear(g)
    print("$:", capture(g, "$"))
    cur = g.log.cursor
    g.press("p")
    for _ in range(5):
        if isinstance(g.need, YnNeed):
            print("Q:", g.need.prompt)
            g.press("n")
    clear(g)
    print("pay:", new_msgs(g, cur))
    # attack lichen diagonally (north-west)
    cur = g.log.cursor
    for _ in range(6):
        if g.obs.cell(8, 13).char != "F":
            break
        g.press("F")
        g.press("y")
        clear(g)
    print("fight:", new_msgs(g, cur))
    print(g.screen())
