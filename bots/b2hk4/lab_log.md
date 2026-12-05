# hk4 lab log

Notes from each session: what you tried, what happened, what to try next.
Record what burned time, so the SDK and the knowledge base can improve.
Labels: INTERFACE = SDK / wire / prompts / reading the screen. GAME = NetHack
decision or knowledge gap. SELF = bug in my own script logic.

## Summary of lives

- Life 1: Valkyrie. Died on Dlvl 4, turn ~1263, XL 3. Cause: starved
  (fainted from hunger, then killed). My hunger check never matched (SELF).
- Life 2: Valkyrie. Died on Dlvl 3 during a 250-step run, turn ~1100-1200 by
  my estimate, XL 1-2. The "no food to eat" message printed three times just
  before. I did not capture the death text, so the exact killer is unverified;
  starvation is the likely cause (GAME/SELF: no food kept, no prayer at Weak).
- Life 3: Valkyrie (human, lawful). Alive at the end: Dlvl 7, XL 4, HP 42/42,
  turn 3546. Saved with `nhsdk stop hk4`.
- About 75 script runs in total (including probes and debug helpers).

## Session notes (chronological)

- create.py: first run printed every menu (1 run). Second run failed mypy
  strict: missing annotations on helper functions (INTERFACE/strictness, 1 run).
  Later run: the "other: command" branch spammed output on the command prompt
  (SELF; fixed).
- play.py explorer, bugs found in order (all SELF unless noted):
  1. `>` under the hero glyph is invisible in obs.rows(), so I stood on stairs
     and never descended (INTERFACE: terrain under @ is hidden; ~1 run).
  2. Frontier tie-break oscillated between two adjacent corridor squares,
     about 120 turns (SELF; fixed with a visited set).
  3. Treated boulder glyph "`" as floor: 120 steps of "You try to move the
     boulder, but in vain" (SELF; boulder glyph is "`" in this build).
  4. Status text is space-padded ("Hungry   ", "Dlvl:1  "), so exact-match
     checks failed (INTERFACE: values are not trimmed; SELF to not strip).
  5. Closed doors "+" were not frontier, so the explorer declared a level done
     early (SELF).
  6. Open doors draw as brown "|" or "-" (same glyphs as walls). Only colour
     tells them apart. Without that they were impassable (INTERFACE; cost
     ~3 runs to notice).
  7. Diagonal moves into or out of a door are refused with no message and no
     turn passing (INTERFACE: silent refusal; GAME rule). Caused a 30-step
     loop and a 200-step loop before the blocked-square memory existed.
  8. hero() took the first "@" in the map, which was a shopkeeper. The cursor
     (`game.obs.cursor`) is the hero. The explorer aimed at the shopkeeper for
     ~3 runs (INTERFACE: several "@" glyphs, and the docs do not say to use
     the cursor up front; SELF for using find()).
  9. Statue drawn with a monster letter: the bot "attacked" it, actually
     stepped onto it, the glyph flipped, and it oscillated (INTERFACE: statue
     and monster glyphs are the same letter).
  10. A peaceful shopkeeper stood in a doorway: every "attack" was a no-op
      (no kill, no move, message "You do not owe Adjama anything"). Looped
      about 300 turns on one run until I added an attack counter (INTERFACE:
      no "Really attack?" prompt was shown; no message says it is peaceful).
- Eating: the eat prompt is "What do you want to eat? [de or ?*]". It came
  through as a YnNeed with choices None. The first letter inside the brackets
  is the food item (INTERFACE: choices are not published for this prompt; the
  bracket text is the only list).
- Hunger: "hunger" status key appears only when Hungry/Weak/Faint. Life 1
  fainted at turn ~1263 after I failed to eat (SELF).
- Pet kitten counts as an adjacent monster ('f'), so the bot swaps with it.
- Prayer: implemented, but never reached: prayer code only runs at low HP with
  turn >= 150, and no run reached low HP after that point. Untested (GAME
  knowledge; see the learnings note).
- "nhsdk state" after a death prints a Python socket traceback, not "episode
  closed" (INTERFACE, small).
- Background runs: a run that exceeded the 120 s tool timeout was moved to the
  background; I killed it and re-ran with `timeout 115` (INTERFACE/tooling).
