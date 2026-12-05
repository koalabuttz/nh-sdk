import sys
sys.path.insert(0, "/home/user/nh-sdk/bots/hk4")
from nhsdk import Game, AckNeed, MenuNeed, YnNeed
from lib import choose, where


PREF = {
    "role": r"Archeologist",
    "race": r"^(human|dwarf|gnome)$",
    "gender": r"^(male|female)$",
    "align": r"^(lawful|neutral|chaotic)$",
}


def main(game: Game) -> None:
    for step in range(30):
        need = game.need
        if need is None:
            print("closed"); return
        print("step", step, where(game))
        if isinstance(need, YnNeed):
            game.press("n")
        elif isinstance(need, AckNeed):
            game.ack()
        elif isinstance(need, MenuNeed):
            rows = [r.text for r in game.menu_rows() if r.selectable]
            print("  rows:", rows)
            if any("tutorial" in r.lower() for r in rows) or "Do you want a tutorial" in game.text():
                choose(game, r"No, just start play")
            elif any("Archeologist" in r for r in rows):
                choose(game, PREF["role"])
            elif any(r in ("human", "dwarf", "gnome") for r in rows):
                choose(game, PREF["race"])
            elif any(r in ("male", "female") for r in rows):
                choose(game, PREF["gender"])
            elif any(r in ("lawful", "neutral", "chaotic") for r in rows):
                choose(game, PREF["align"])
            elif any("Is this ok" in r or r.lower().startswith("yes") for r in rows):
                choose(game, r"^yes|^y$")
            else:
                print(game.text()[:800]); break
        else:
            print("unexpected", where(game)); break
        if game.closed:
            break
    print(game.screen())
