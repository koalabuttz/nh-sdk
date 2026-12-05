# Prayer

Entries are dated. "Played" means seen in a live game through NH-SDK; "source"
means read in this repository's NetHack source, with the place to check.

## How to pray from a script (played 2026-12-05, commit 84ba487)

```python
from nhsdk import Game, YnNeed, settle


def pray(game: Game) -> str:
    m = game.mark()
    game.press("#")
    game.type("pray")
    if isinstance(game.need, YnNeed):   # "Are you sure you want to pray?"
        game.press("y")
    settle(game)
    return game.since(m).text
```

- The confirmation is on by default (`paranoid_confirmation` includes `pray`
  in the agent profile), so `#pray` always asks "Are you sure you want to
  pray?" with choices `yn`.
- A prayer takes 3 turns. A Valkyrie that searched in place from turn 1
  became Weak at turn 851 and prayed:

  ```text
  You begin praying to Tyr.
  You are surrounded by a shimmering light.
  You finish your prayer.
  You feel that Tyr is satisfied.
  ```

  The hero was still Weak afterwards. See "satisfied" below.

## When a prayer helps (source, `src/pray.c`, 2026-12-05)

- Every character starts with a prayer timeout of 300 (`u_init.c`), and it
  drops by 1 each turn (`allmain.c`).
- Weak or Fainting from hunger is major trouble. Hungry is minor trouble.
  The god listens to major trouble when the timeout is 200 or less (about
  turn 100 onward for a new character), to minor trouble at 100 or less, and
  to a prayer without trouble only at 0 (`can_pray`).
- Praying too soon is costly: the timeout goes up, Luck drops by 3 and the
  god's anger rises (mildest message: "You feel that Tyr is displeased."). Negative Luck or an
  angry god makes later prayers fail too.
- A prayer that is heard resets the timeout to a random value with a median
  around 350 (`rnz(350)` in `pleased`), so do not count on a second prayer
  soon after.

## "satisfied" means the fix was a coin flip (source and played, 2026-12-05)

- The first line of a heard prayer names your alignment record: "well-pleased"
  (14 or more), "pleased" (4 to 13), "satisfied" (below 4) (`pleased`).
- Below 4 the god fixes your worst trouble only if the record is above 0, or
  on a 50% roll at 0. With 4 or more the worst major trouble is always fixed.
- Starting records: Archeologist, Barbarian, Healer, Knight, Monk, Ranger,
  Rogue and Samurai start at 10. Caveman, Priest, Tourist, Valkyrie and Wizard
  start at 0 (`initrecord` in `src/role.c`), and killing hostile monsters is
  the usual way it rises. The Valkyrie above had killed nothing (its kitten
  killed the only monster), so its record was 0 and the roll failed.
