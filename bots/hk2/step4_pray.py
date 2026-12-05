"""Step 4: pray (fainting from hunger is major trouble; prayer timeout is ~0 by turn 900)."""

from nhsdk import AckNeed, Game, KeyNeed, LineNeed, YnNeed


def main(game: Game) -> None:
    if not isinstance(game.need, KeyNeed):
        game.cancel()
    game.press("#")
    print("after #:", game.need)
    if isinstance(game.need, LineNeed):
        game.type("pray")
    for _ in range(10):
        need = game.need
        if need is None:
            break
        if isinstance(need, YnNeed):
            print("YN:", need.prompt)
            game.press("y")
        elif isinstance(need, AckNeed):
            print("ACK:", game.text()[:200])
            game.ack()
        elif isinstance(need, KeyNeed):
            break
        else:
            print("other:", need)
            game.cancel()
    print(game.screen())
