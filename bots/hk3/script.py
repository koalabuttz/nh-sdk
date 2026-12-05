"""hk3: first script. Run with: nhsdk run hk3 bots/hk3/script.py"""

from nhsdk import Game


def main(game: Game) -> None:
    print(game.screen())
    need = game.need
    if need is None:
        return
    # The game is waiting on you. need.kind says what it wants:
    # command/key/direction -> game.press("h"); yn -> game.press("y");
    # menu -> game.select([...]) after game.menu_rows(); ack -> game.ack();
    # line/extcmd -> game.type("..."); position -> game.position(x, y).
    print("waiting for:", need)
