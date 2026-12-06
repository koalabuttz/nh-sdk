"""Answer the death questions with n and read the tombstone line."""

from nhsdk import AckNeed, Game, MenuNeed, YnNeed


def finish_if_dead(game: Game) -> None:
    """If the hero died (a death question is open), answer no to all and print the ending."""
    need = game.need
    if not (isinstance(need, YnNeed) and "possessions" in need.prompt) and not game.closed:
        return
    for _ in range(30):
        if game.closed:
            break
        need = game.need
        if need is None:
            break
        if isinstance(need, YnNeed):
            game.press("n")
        elif isinstance(need, AckNeed):
            game.ack()
        elif isinstance(need, MenuNeed):
            game.select([])
        else:
            break
    print("ENDING", game.ending)


def main(game: Game) -> None:
    finish_if_dead(game)
    print("closed", game.closed)
