"""b3hk1: see what the shopkeeper wants (pay the bill with p, then report)."""

from nhsdk import Game, YnNeed, settle


def main(game: Game) -> None:
    m = game.mark()
    game.press("p")
    for _ in range(4):
        if game.at_command or game.closed:
            break
        need = game.need
        print("  need:", need)
        if isinstance(need, YnNeed):
            print("  prompt:", need.prompt)
            game.press("n")
        else:
            game.cancel()
    settle(game)
    print("  messages:", [x.text for x in game.since(m).messages])
    print("  gold:", game.obs.stats.gold, "at_command", game.at_command)
