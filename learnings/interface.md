# The game's interface, as scripts see it

Entries are dated. "Played" means seen in a live game through NH-SDK.

## Counts (played 2026-12-05, commit 84ba487)

- `game.count("s", 50)` types `50s`. The game prints "Count: 50" as a
  message, so it is in `game.last.messages`. The count stops early on
  anything that needs attention: "You stop searching." follows a monster
  coming into view, a hunger change ("Valkyrie needs food, badly!"), or an
  attack.

## Travel (played 2026-12-05, commit 84ba487)

- `travel_to(game, "<")` on the hero's own staircase returns `arrived`
  without moving and without using time.
- `travel_to(game, ">")` before the down staircase has been seen returns
  `not_found` (the game says "Can't find dungeon feature '>'.").
- A long `travel` can stop short (`stopped`) and reach the square on the
  next call.

## Statues, pets and piles (2026-12-05)

- Played: your pet's cell has `Fact.PET` and the hero's has `Fact.HERO`.
- Source, not yet seen in play: a statue is drawn as the letter of the
  monster it shows, in the statue's colour, and its cell has `Fact.STATUE`; a
  square whose top object has others under it has `Fact.PILE`
  (`src/display.c`, glyph flags; `win/agent/winagent.c`, `agent_cell_facts`).
  If you see a statue or a pile, check this and replace "source" with
  "played".
