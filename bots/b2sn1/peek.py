from nhsdk import Game
def main(game: Game) -> None:
    rows = game.obs.rows()
    for y,r in enumerate(rows):
        for x,c in enumerate(r):
            if c in "|-":
                cl = game.obs.cell(x,y)
                if cl.color not in ("gray","grey"): print(x,y,c,cl.color)
