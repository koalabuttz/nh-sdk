from nhsdk import Game
import sys
sys.path.insert(0, "/home/user/nh-sdk/bots/sn2")
import lib
def main(game: Game) -> None:
    for i in range(30):
        lib.clear(game)
        game.press("F"); game.press("h")
        print(i, [m.text for m in game.obs.messages], game.obs.status["hitpoints"].text, game.obs.status["time"].text)
