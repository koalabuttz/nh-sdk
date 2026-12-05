from nhsdk import Game, YnNeed, LineNeed
from lib import clear


def main(game: Game) -> None:
    g = game
    clear(g)
    g.press("#")
    g.type("quit")
    for _ in range(20):
        if g.need is None:
            break
        if isinstance(g.need, YnNeed):
            print("Q", g.need.prompt)
            if "Really quit" in g.need.prompt:
                g.press("y")
            else:
                g.press("n")
        else:
            clear(g)
            if g.at_command:
                break
    print(g.ending if hasattr(g, "ending") else "")
