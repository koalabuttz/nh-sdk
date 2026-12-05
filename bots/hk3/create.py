"""hk3: create a Samurai. Run: nhsdk run hk3 bots/hk3/create.py"""

from nhsdk import Game, AckNeed, MenuNeed, YnNeed, KeyNeed

from lib import pick_menu, first_selectable


def main(game: Game) -> None:
    for step in range(30):
        need = game.need
        if need is None:
            print("episode closed")
            return
        if isinstance(need, YnNeed):
            if "ynaq" in need.prompt or "pick" in need.prompt:
                print("step", step, "yn:", need.prompt)
                game.press("n")
            elif "tutorial" in need.prompt.lower():
                game.press("n")
            else:
                print("step", step, "yn other:", need.prompt)
                game.press("y")
        elif isinstance(need, AckNeed):
            print("step", step, "ack:", game.text()[:200].replace("\n", " | "))
            game.ack()
        elif isinstance(need, MenuNeed):
            text = game.text()
            print("step", step, "menu:", text[:300].replace("\n", " | "))
            if "Archeologist" in text:
                pick_menu(game, r"Samurai")
            elif "tutorial" in text.lower():
                pick_menu(game, r"No, just start play")
            elif "Is this ok" in text or "ok?" in text:
                pick_menu(game, r"^y|Yes")
            elif "Do you want" in text:
                pick_menu(game, r"No, just start play")
            else:
                first_selectable(game)
        else:
            print("step", step, "other need:", need)
            return
        if game.closed:
            print("episode closed after step", step)
            return
    print("stopped after 30 steps")
