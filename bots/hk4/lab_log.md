# hk4 lab log

Three Archeologists, all lawful male humans, all at XL1 when they died. No
experience gained: diving at XL1 means no fights were needed for XP.

## What works (verified in play)

- Character creation: `nhsdk run` with `YnNeed` -> `n`, then menus dispatched by
  row text (`an Archeologist`, `human`, `male`, `lawful`, `Yes; start game`,
  `No, just start play`). The tutorial menu appears after an AckNeed. "No, just
  start play" works (learnings/character-creation.md is right).
- Starting inventory (`i`): a +2 bullwhip (wielded), a +0 pick-axe (alternate
  weapon), leather jacket, fedora, 3 food rations, tinning kit, sack, touchstone.
  A little dog starts with the hero.
- Digging down: `a`, `e`, `>` (YnNeed "What do you want to use or apply?", then
  KeyNeed direction, then `>`). It takes about 25-30 turns per level and drops
  you to the next level with "You dig a hole through the floor. You fall
  through..." (one `--More--` at most). Confirmed on Dlvl 1 to 11.
- Prayer: `#`, `game.type("pray")`, then `y` at the yes/no question. At turn 203
  with HP 3 it healed to full and raised max HP 13 -> 18. Pray only after turn
  ~110 (prayer timeout starts near 300; major trouble needs it <= 200). Confirmed
  once in char 1; I did not test a second prayer.
- Waiting next to a hostile: `s` and `.` are refused ("You already found a
  monster", "Are you waiting to get hit?") and do not advance the turn. `m.`
  works and advances time. Counted rest `20s` works when nothing is adjacent.

## What did not work or surprised me

- On the up staircase at game start, digging says "The stairs are too hard to
  dig in." The map shows `@` over the stairs, so the script cannot see the
  staircase. Step onto any `.` and dig again.
- Elbereth in the dust (`E`, `-`, `n` if asked, ack, then typing "Elbereth")
  did not stop a goblin in char 2 (it kept hitting). I then rested beside it
  and died. Do not rely on dust Elbereth as an escape here.
- Farlook `;` opens a position prompt, not a menu, and my cancel() left a menu
  open. Not needed for play.

## Strategy findings (guesses marked as such)

- Dive-only at XL1 reaches Dlvl 8 to 11 in about 200 to 330 turns. The deaths
  came at HP 13 max. Guess: the monsters at Dlvl 8+ hit for more than 13 HP in a
  few turns, so XL1 diving stops being viable around Dlvl 8 to 11.
- Resting to 75% HP before each dig, with `20s` when nothing is adjacent, kept
  char 3 alive from Dlvl 4 to Dlvl 10. Death at Dlvl 11 came from an unseen
  monster during a dig.
- Next time (guess): gain a few levels on Dlvl 1 to 4 before diving, keep the
  dog, and print HP each loop so that a bad fight shows up in the log.
