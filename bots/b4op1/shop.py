"""Emergency: get gold, sell a potion and the dagger, buy and eat food."""
from nhsdk import Game, MenuNeed, YnNeed, settle, travel


def go(game: Game, x: int, y: int) -> bool:
    for _ in range(25):
        settle(game)
        if game.obs.hero == (x, y):
            return True
        r = travel(game, x, y)
        if r.reason == "prompt":
            print("prompt", game.need)
            if isinstance(game.need, YnNeed):
                game.press("n")
    settle(game)
    return game.obs.hero == (x, y)


def say(game: Game, c: int) -> None:
    for m in game.log.since(c):
        print("   ", m.text)


def main(game: Game) -> None:
    settle(game)
    c = game.log.cursor
    if go(game, 26, 14):
        game.press("e")
        if isinstance(game.need, YnNeed) and "floating eye corpse" in game.need.prompt:
            game.press("y")
        elif not game.at_command:
            game.cancel()
        settle(game)
        game.press(",")
        if isinstance(game.need, MenuNeed):
            game.select([r for r in game.menu_rows() if r.selectable and "dagger" in r.text][:1])
        settle(game)
    say(game, c)
    print("gold", game.obs.stats.gold, "hero", game.obs.hero)
    c = game.log.cursor
    ok = go(game, 5, 14)
    say(game, c)
    print("in shop", ok, game.obs.hero, game.obs.stats.hunger)
    if not ok:
        return
    for letter in "kb":
        c = game.log.cursor
        game.press("d")
        if isinstance(game.need, YnNeed) and game.need.letters and letter in game.need.letters:
            game.press(letter)
            for _ in range(3):
                if isinstance(game.need, YnNeed):
                    print("Q:", game.need.prompt)
                    game.press("y")
            settle(game)
        else:
            game.cancel()
            settle(game)
        say(game, c)
    print("gold", game.obs.stats.gold)
    c = game.log.cursor
    if go(game, 4, 14):
        game.press(",")
        if isinstance(game.need, MenuNeed):
            print([r.text for r in game.menu_rows()])
            game.select([r for r in game.menu_rows() if r.selectable and "tripe" in r.text][:1])
        settle(game)
        say(game, c)
        c = game.log.cursor
        game.press("p")
        for _ in range(4):
            if isinstance(game.need, YnNeed):
                print("Q:", game.need.prompt)
                game.press("y")
            elif isinstance(game.need, MenuNeed):
                print("M:", [r.text for r in game.menu_rows()])
                game.cancel()
        settle(game)
        say(game, c)
        c = game.log.cursor
        game.press("e")
        if isinstance(game.need, YnNeed) and "eat it" in game.need.prompt:
            game.press("n")
        if isinstance(game.need, YnNeed) and game.need.letters:
            print("eat letters", game.need.prompt)
            game.press(game.need.letters[-1])
        settle(game)
        say(game, c)
    print(game.obs.stats.hunger, game.obs.stats.gold)
