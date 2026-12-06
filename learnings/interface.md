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

## Travel, doors, pets and stairs (played 2026-12-06, batch 4 and seeds 101, 104)

- Travel never opens a closed door: the game skips autoopen while running
  or travelling (`src/hack.c` `test_move`). In batch 4 "That door is
  closed." appeared 105 to 250 times in six of eight transcripts, from bots
  re-travelling into the same door. Since 2026-12-06 `travel` returns
  `door` with `result.blocker` at the door; step into it with its direction
  key to open it (seed 104: the door three squares east of the start opens
  this way).
- A pet in a corridor stops travel about one try in seven ("You stop.  Your
  little dog is in the way!"); otherwise you swap places. `travel` now
  returns `blocked` for it, with `result.blocker` at the pet.
- The map cannot show a staircase under the hero or under an object, so
  `obs.find(">")` misses it. Five batch 4 bots walked away from a `>` they
  stood on (one for about 2,500 turns). Since 2026-12-06 use
  `obs.under_hero`, `obs.terrain(x, y)` or `obs.find(">", terrain=True)`;
  `travel_to(game, ">")` and `here(game)` always worked.
- `i` is a pick-one menu in 5.0, and a row's `text` does not include its
  letter (`row.letter` has it). Two batch 4 bots parsed letters out of the
  text, found nothing, and lost a dagger and 80 hungry turns. Use
  `inventory(game)`.

## Statues, pets and piles (2026-12-05)

- Played: your pet's cell has `Fact.PET` and the hero's has `Fact.HERO`.
- Source, not yet seen in play: a statue is drawn as the letter of the
  monster it shows, in the statue's colour, and its cell has `Fact.STATUE`; a
  square whose top object has others under it has `Fact.PILE`
  (`src/display.c`, glyph flags; `win/agent/winagent.c`, `agent_cell_facts`).
  If you see a statue or a pile, check this and replace "source" with
  "played".

## Death and quitting (played 2026-12-05, seed 42, Archeologist)

- After "You die..." the game asks, in order: "Do you want your possessions
  identified?", "Do you want to see what you had when you died?", "... your
  attributes?", "... an account of creatures vanquished?", "... your conduct
  and achievements?", "... the dungeon overview?" (each `ynq`). Then an empty
  text window, then one text window with the tombstone and "Goodbye".
  Answering `q` to a question skips the rest of the questions and the
  tombstone too: with `q` at the first question nothing more was shown, so
  the cause of death was lost. Answer `n` to skip one question.
  Escape (`game.cancel()`) behaves differently (played 2026-12-06, seed 42):
  it goes on to the next question, but escaping all of them still ends the
  game with no tombstone. Batch 4 bots did this in 10 of 65 deaths.
- The tombstone is the only place the game names the cause of death
  ("killed by falling down a mine shaft"). Since 2026-12-05 the SDK
  puts it in `game.log` and `game.ending`, and `nhsdk run` and `nhsdk state`
  print it. Since 2026-12-06, when the tombstone was skipped,
  `game.ending` holds the last command's messages ("You fall through...",
  "You die...") instead.
- An Archeologist that digs down through a hole with a few hit points left
  can die from the fall itself ("killed by falling down a mine shaft").
- `#quit` asks "Really quit without saving?", the same questions without the
  tombstone, then a text window: "Sayonara Agent the Samurai...", "You quit
  in The Dungeons of Doom on dungeon level 1 with 0 points, ...".

