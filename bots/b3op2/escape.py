from nhsdk import Game, YnNeed, travel_to
from lib import Bot, clear, new_msgs


def main(game: Game) -> None:
    g = game
    b = Bot(g)
    clear(g)
    print("hero", g.obs.hero)
    for k in "kk":
        cur = g.log.cursor
        g.press(k)
        if isinstance(g.need, YnNeed):
            print("Q", g.need.prompt)
            g.press("n")
        clear(g)
        print(k, g.obs.hero, g.obs.stats.hp, new_msgs(g, cur))
        if b.low_hp() and b.can_pray(500):
            b.pray()
    for _ in range(6):
        if b.low_hp() and b.can_pray(500):
            b.pray()
        cur = g.log.cursor
        r = travel_to(g, "<")
        clear(g)
        print("travel", r.reason, g.obs.hero, g.obs.stats.hp, new_msgs(g, cur)[-4:])
        if r.reason == "arrived" or g.closed:
            break
    b.save()
    print(g.screen())
