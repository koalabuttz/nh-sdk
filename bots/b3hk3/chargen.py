"""b3hk3: character creation, human lawful female Valkyrie."""

from nhsdk import AckNeed, Game, MenuNeed, YnNeed, settle


def main(game: Game) -> None:
    for _ in range(25):
        if game.at_command:
            break
        need = game.need
        if isinstance(need, YnNeed):
            if "pick character" in need.prompt:
                game.press("n")
                continue
            print("yn prompt:", need.prompt)
            return
        if isinstance(need, AckNeed):
            game.ack()
            continue
        if isinstance(need, MenuNeed):
            rows = [r.text.lower() for r in game.menu_rows()]
            text = need.menu + " " + need.content
            if "no, just start play" in rows:
                game.select("no, just start play")
            elif "yes; start game" in rows:
                game.select("yes; start game")
            elif "a valkyrie" in rows:
                game.select("a valkyrie")
            elif "human" in rows:
                game.select("human")
            elif "female" in rows:
                game.select("female")
            elif "lawful" in rows:
                game.select("lawful")
            elif "Do you want a tutorial?" in text or "tutorial" in text.lower():
                game.select("no, just start play")
            else:
                print("unknown menu:", text[:300], rows)
                return
            continue
        print("unexpected need:", need)
        return
    r = settle(game)
    print(r.reason, game.obs.stats.hp, game.obs.stats.xl, game.obs.hero)
    print(game.screen())
