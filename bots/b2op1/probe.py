from nhsdk import Game


def main(game: Game) -> None:
    o = game.obs
    print("cursor", o.cursor)
    for (x, y) in o.find("@") + o.find("d"):
        print(x, y, o.cell(x, y))
    print([ (w.content, w) for w in o.windows][:5])
    print(o.raw.keys() if isinstance(o.raw, dict) else None)
