import sys
sys.path.insert(0, "/home/user/nh-sdk/bots/hk4")
from nhsdk import Game
from lib import where


def main(game: Game) -> None:
    game.press("a")
    print("1", where(game))
    game.press("e")
    print("2", where(game))
    game.press(">")
    print("3", where(game))
    for i in range(6):
        if game.closed:
            break
        n = game.need
        print(i, where(game), [m.text for m in game.obs.messages])
        if type(n).__name__ == "AckNeed":
            game.ack()
        elif type(n).__name__ == "KeyNeed":
            break
        else:
            break
    print(game.screen())
