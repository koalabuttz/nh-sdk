# hk4 friction

## 1. Role menu dispatch by text (character creation), 2 wasted runs
- Trying: script that answers the character-creation menus.
- What went wrong: my first script matched "role" in the menu text. The role
  menu's non-selectable header row reads `<role> <race> <gender> <alignment>`,
  so the check misfired. Second try: `LookupError: no menu row matches
  'Archeologist'; rows: ['human', 'dwarf', 'gnome', ...]` (race menu was up).
- Cost: 2 `nhsdk run` calls.
- Cause: my own script (dispatch by text). Interface is fine; the header row is
  a selectable=False MenuRow, which is easy to match by accident.
- Fix: dispatch on the selectable row texts (`Archeologist`, `human`, `male`,
  `lawful`, `Yes; start game`, `No, just start play`).

## 2. Current menus were left open by my first run
- A `nhsdk run` that does not answer a menu leaves it open; the next run starts
  inside it (step 0 was the role menu). Not a bug, but a script must handle
  whatever menu is open. Cost: nothing extra once dispatch was row-based.

## 3. Digging down on the up staircase fails with no hint of the cause
- `a`, `e`, `>` on Dlvl 1 gave: `The stairs are too hard to dig in.` The hero
  stands on `<` at game start, and the map cell under the hero shows `@`, so
  the script cannot see the staircase on the screen.
- Cost: 1 run (dig1.py, then a second run of dive.py that also tripped on it).
- Cause: interface (the cursor glyph hides the terrain under the hero). Fix in
  my script: when the message says "too hard", step onto a `.` and dig again.
  Possible SDK gap: no way to ask what terrain is under the hero.

## 4. Pets and monsters look identical in the map
- `d` for the little dog and `k` for a kobold are both letters. My adjacency
  check treats a neighbour `d` as a hostile and attacks it (moving into a pet
  swaps places, so the result was harmless). Cost: none visible yet.
- Cause: interface. Colour is in `game.obs.cell(x, y).color` but I have not
  checked whether the pet shows a different colour in practice.

## 5. Creation dispatch: "an Archeologist" vs "Archeologist"
- The role row text is `an Archeologist`, not `Archeologist`. My exact-equality
  check fell through to the "print and break" branch: `[need menu]` left open.
- Cost: 1 `nhsdk run`. Cause: my script, but the SDK could help: menu rows carry
  article prefixes (`an Archeologist`, `a Healer`), and the docs don't say so.

## 6. Dig-dive at XL1 killed char 1 on Dlvl 8 (turn 207)
- Script `dive.py` (v2) dug 4 levels in one run (Dlvl 2 -> 6), then v3 went
  6 -> 8. At HP 3 it prayed (turn 203, prayer succeeded: max HP 13 -> 18,
  HP restored), then kept swinging at an adjacent pony with no retreat. Died at
  turn 207: `You die...`.
- Cost: 1 run. Cause: my play policy (no retreat, no rest, dove at XL1).
  Game rule I did not know: a pet-less XL1 character diving to Dlvl 8 meets
  monsters like ponies with 13 HP. Note that monster difficulty scales with
  depth and XL, so XL1 is safer per level than XL5, but HP is the limit.

## 7. `s` and `.` do nothing next to a monster; time does not advance
- `game.press("s")` next to a hostile: `You already found a monster. Use 'm'
  prefix to force another search.` and `Are you waiting to get hit? Use 'm'
  prefix to force a no-op (to rest).` The turn counter (`time`) stays put, so a
  loop that waits this way spins without the game moving (my rest loop
  ran 10 iterations at the same turn). Fix: `game.keys("m.")` works and advances
  time. Cause: game rule, not in the SDK docs or CLAUDE.md.

## 8. Elbereth did not keep a goblin off me (char 2 died, Dlvl 2, turn 106)
- I engraved Elbereth at HP 4/13 with an `o` adjacent, then waited with `m.`
  next to it for about 20 turns. The `o` was a goblin. It hit me at HP 5-6 and
  I died. I did not check the engraving (`:` look) or whether it had worn off.
- Cause: my play (I should have killed a goblin, which has about 3 HP, rather
  than rest beside it). Game rule I did not know: in this version a scared monster
  can erode the engraving, and an engraving in the dust is not reliable.
  Run cost: about 6 runs spent on the rest/Elbereth experiment.

## 9. Farlook `;` opens a position prompt, not a menu
- `game.press(";")` left a `MenuNeed(menu='m8')` (the need printed as a menu,
  with the text `Pick a monster, object or location.`), so my `cancel()` left
  the game in a state I did not expect. Not a bug, just unclear. I did not
  need farlook.

## 10. Char 3: no HP printout inside the dig loop, so the death was invisible until it happened
- Char 3 dug from Dlvl 1 to Dlvl 10 in 3 runs (turn 254, HP 8/13). The next run
  rested to full (fine), dug, and died on Dlvl 11 at turn 335: the run output was
  `You stop digging. / It bites! / You die...` with an `I` (remembered unseen
  monster) beside `@`. I had no per-turn log of HP, so I cannot say how fast
  HP fell or which monster it was. Cost: no extra runs, but I lost the chance to
  react.
- Cause: my script (the dig loop does not print or stop on HP). Interface: a
  monster that is unseen (dark room or invisible) shows as `I`; my adjacency
  check treats `I` as a monster letter, but attacking an `I` square that has
  nothing there just wastes a turn.
- What I would do next time: print HP each loop and leave the dig at HP < 50%
  when a monster is adjacent; use the up stairs `<` as an escape.

## 11. Dig-dive results (3 chars, all Archeologist)
- Digging with the starting pick-axe (`a`, `e`, `>`) is about 25-30 turns per level,
  and it works from any non-stair square. It is the fastest way down and needs
  one `nhsdk run` per 3 levels with my loop. The stairs square is refused: "The
  stairs are too hard to dig in." (see entry 3).
- The depth reached at XL1 was 8, 2 and 11. The deaths were a pony (Dlvl 8),
  a goblin (Dlvl 2, after I rested beside it), and an unseen biter (Dlvl 11).
