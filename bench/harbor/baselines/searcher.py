"""Search in place until the life ends: a fast, dumb test player."""
from nhsdk import Game, GameOver, settle


def main(game: Game) -> None:
    try:
        for _ in range(3000):
            if game.closed:
                return
            if not game.at_command:
                r = settle(game)
                if not r.ok:
                    game.cancel()
                    continue
            game.keys("20s")
            if game.last is not None and game.last.quiet:
                game.keys("ms")
    except GameOver:
        return
