from nhsdk import Game
from op1lib import Player


def main(game: Game) -> None:
    p = Player(game, verbose=False)
    for i in range(200):
        if p.ch(60, 2) != " ":
            break
        p.attack("j")
        if "kill" in p.recent(3) or "destroy" in p.recent(3):
            break
    print(i, p.recent(6), p.hp(), p.ch(60, 2))
    p.persist()
