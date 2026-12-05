"""Create a Valkyrie (human, female, neutral/lawful) and decline the tutorial."""
from nhsdk import Game, YnNeed, MenuNeed, AckNeed


def pick(game: Game, pat: str) -> bool:
    for r in game.menu_rows():
        if r.selectable and pat.lower() in r.text.lower():
            game.select([r])
            return True
    return False


def main(game: Game) -> None:
    for _ in range(40):
        need = game.need
        if need is None:
            break
        if isinstance(need, YnNeed) and "pick character" in need.prompt:
            game.press("n")
        elif isinstance(need, MenuNeed):
            txt = game.text()
            print("MENU:", txt[:300].replace("\n", " | "))
            done = False
            for pat in ("no, just start", "valkyrie", "human", "female", "lawful", "yes"):
                if pick(game, pat):
                    done = True
                    break
            if not done:
                print("unknown menu")
                break
        elif isinstance(need, AckNeed):
            print("ACK:", game.text()[:300])
            game.ack()
        else:
            break
    print(game.screen())
