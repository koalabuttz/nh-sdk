"""hk4: answer a pending eat prompt with the first letter it offers."""

from nhsdk import Game, YnNeed


def main(game: Game) -> None:
    need = game.need
    if isinstance(need, YnNeed) and "eat" in need.prompt:
        game.press("d")
    print("now:", game.screen().splitlines()[0:3])
    print("status", game.obs.status_text("hunger"))
