"""hk3: character creation. Valkyrie, then accept defaults, decline tutorial."""
import re
from nhsdk import Game, MenuNeed, YnNeed, AckNeed


def pick(game: Game, pattern: str) -> None:
    rows = [r for r in game.menu_rows() if r.selectable and re.search(pattern, r.text, re.I)]
    if not rows:
        print("no match for", pattern, "in", game.text()); rows = [r for r in game.menu_rows() if r.selectable][:1]
    game.select(rows[:1])


def main(game: Game) -> None:
    for _ in range(30):
        need = game.need
        if need is None:
            print("closed"); return
        print("== need", need.kind, getattr(need, "prompt", ""))
        if isinstance(need, YnNeed):
            game.press("n" if "pick" in (getattr(need, "prompt", "") or "") else "y")
        elif isinstance(need, MenuNeed):
            text = game.text()
            print(text[:300].replace("\n", " | "))
            if "tutorial" in text.lower():
                pick(game, r"just start play"); return
            if "ok" in text.lower() and "Is this ok" in text:
                pick(game, r"^y|yes"); continue
            if "Valkyrie" in text or "role" in text.lower() and "Valkyrie" not in text:
                pick(game, r"Valkyrie")
            else:
                pick(game, r"human|dwarf|female|neutral|lawful|chaotic")
        elif isinstance(need, AckNeed):
            print(game.text()[:300].replace("\n", " | "))
            game.ack()
        else:
            game.press("y")
    print(game.screen())
