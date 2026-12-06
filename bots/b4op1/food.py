"""Look at every visible % and go eat the nearest edible one."""
from nhsdk import Game, YnNeed, look, settle, travel


def main(game: Game) -> None:
    settle(game)
    for (x, y) in game.obs.find("%"):
        r = look(game, x, y)
        print((x, y), r.text)
    targets = game.obs.find("%")
    if not targets:
        return
    x, y = targets[0]
    for _ in range(8):
        r = travel(game, x, y)
        settle(game)
        print(r.reason, game.obs.hero)
        if game.obs.hero == (x, y):
            break
    if game.obs.hero != (x, y):
        return
    c = game.log.cursor
    game.press(",")
    print(game.need)
    if not game.at_command:
        print(game.screen())
        return
    settle(game)
    print([m.text for m in game.log.since(c)])
