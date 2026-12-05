import sys
sys.path.insert(0, "/home/user/nh-sdk/bots/hk4")
from nhsdk import Game
from lib import adjacent_letters, clear_prompts, hp


def main(game: Game) -> None:
    for i in range(60):
        clear_prompts(game)
        if game.closed or game.need is None:
            break
        cur, mx = hp(game)
        if cur >= mx * 0.8:
            break
        game.keys("m." if adjacent_letters(game) else "20s")
    print("rested to", hp(game), "time", game.obs.status_text("time"), where_msgs(game))


def where_msgs(game: Game) -> list[str]:
    return [m.text for m in game.obs.messages][-3:]
