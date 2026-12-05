"""Character creation: Valkyrie, human, decline tutorial."""
from nhsdk import Game, YnNeed, MenuNeed, AckNeed

PREFS = ["Valkyrie", "human", "female", "lawful", "Yes; start game", "No, just start play"]


def main(game: Game) -> None:
    for _ in range(20):
        need = game.need
        if need is None:
            print("closed")
            return
        prompt = str(getattr(need, "prompt", "") or "")
        if isinstance(need, YnNeed):
            game.press("n" if "[ynaq]" in prompt else "y")
        elif isinstance(need, AckNeed):
            game.ack()
        elif isinstance(need, MenuNeed):
            rows = [r for r in game.menu_rows() if r.key is not None and r.selectable]
            texts = [r.text for r in rows]
            pick = None
            for want in PREFS:
                for r in rows:
                    if want.lower() in r.text.lower():
                        pick = r
                        break
                if pick is not None:
                    break
            if pick is None:
                print("no pick among", texts)
                return
            print("pick", pick.text)
            game.select([pick])
        else:
            print("OTHER", need.kind, prompt)
            return
    print("final need", game.need)
