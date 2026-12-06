from nhsdk import Game, settle, travel_to, look


def main(game: Game) -> None:
    o = game.obs
    print("hero", o.hero, "downs", o.find(">"), "traps", o.find("^"))
    for x in range(66, 74):
        print(x, [o.cell(x, y).char for y in range(15, 20)])
    for p in o.find("^"):
        print(p, look(game, p[0], p[1]).text)
    r = travel_to(game, ">")
    print(r.reason, game.obs.hero, [m.text for m in r.outcome.messages][:8])
    settle(game)
