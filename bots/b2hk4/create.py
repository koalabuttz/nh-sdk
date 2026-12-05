"""hk4: character creation. Valkyrie, pick menu entries by text, decline tutorial."""

from nhsdk import Game, YnNeed, MenuNeed, AckNeed, MenuRow
from typing import Sequence, Optional

PREFER = ["a Valkyrie", "human", "female", "neutral", "lawful", "Yes", "Accept", "Is this ok", "No, just start play", "Do you want a tutorial"]


def pick(rows: Sequence[MenuRow], want: Sequence[str]) -> Optional[MenuRow]:
    for w in want:
        for r in rows:
            if r.selectable and w.lower() in r.text.lower():
                return r
    return None


def main(game: Game) -> None:
    for step in range(30):
        need = game.need
        if need is None:
            print("closed:", game.closed)
            return
        if isinstance(need, YnNeed):
            print("yn:", need.prompt)
            game.press("n" if "pick" in need.prompt else "y")
        elif isinstance(need, AckNeed):
            game.ack()
        elif isinstance(need, MenuNeed):
            rows = game.menu_rows()
            text = " | ".join(r.text for r in rows if r.selectable)
            print("menu:", need.content[:80], "::", text[:300])
            if "tutorial" in text.lower() or "start play" in text.lower():
                r = pick(rows, ["No, just start play"])
            elif "valkyrie" in text.lower():
                r = pick(rows, ["a Valkyrie"])
            elif "human" in text.lower() or "dwarf" in text.lower() or "gnome" in text.lower() or "orc" in text.lower() or "elf" in text.lower():
                r = pick(rows, ["human", "dwarf"])
            elif "female" in text.lower() or "male" in text.lower():
                r = pick(rows, ["female"])
            elif "lawful" in text.lower() or "neutral" in text.lower():
                r = pick(rows, ["lawful", "neutral"])
            else:
                r = pick(rows, ["Yes", "Accept", "y"]) or (rows[0] if rows else None)
            game.select([r] if r else [])
        else:
            return
    print(game.screen())
