# b4hk2 lab log

## Life 1: seed 101, human lawful female Valkyrie (character 20261206T031401Z-b81548b4)

Runs so far are counted from the first `nhsdk run`. Tags: INTERFACE, GAME, SELF.

### Character creation (runs 1-2)
- Run 1 failed: my menu matcher took the race menu for the role menu, because
  the race menu's rows mention "Valkyrie" ("Valkyrie <race> female <alignment>").
  SELF, cost 1 run. The fix was to match on the rows that only one menu has
  ("<role>", "<race>", "<gender>", "<alignment>" headers). Note the header rows
  are the only text unique to each menu.
- Final menu rows: role "a Valkyrie", race "human", gender "female" (only one
  left after "Pick race first" etc.), alignment "lawful" (at the 4th menu).
- Start: "Agent the Stripling", +1 spear, +0 dagger, +3 small shield, one food
  ration. HP 16, AC 6. Little dog pet.

### Inventory (run 3-4)
- INTERFACE, cost 2 runs: `game.press("i")` opens a menu; `settle(game)` does
  not dismiss it (settle stops at menus with mode "one"), so the script sat at
  "waiting: menu". Fix: `game.cancel()` after reading `menu_rows()`. Also
  `i` shows no item letters in the menu rows text; the letter is on `row.letter`.

### Exploring (runs 5-17)
- Travel to frontier squares (known floor next to unknown space) with `travel`.
  First version: frontier included the hero's own square, so travel answered
  "You are already here." 60 times with no time passing. SELF, 1 run.
- Vapor cloud: travel stops with a YnNeed "Step into that vapor cloud?". The
  script answers `y`. A fog cloud vortex sits inside it; it was attacked with F
  for 8 swings with no kill, probably because it is in the vapor. (Not checked.)
- Dlvl1 -> Dlvl3 dive by accident: the "nothing left to explore" fallback called
  descend() at XL2 and the stale `skip` set (squares from the previous level)
  made the next level look explored. SELF, cost 1 run and ~2 levels of danger.
  Fixed: skip/failed reset on depth change; descend only at XL >= depth+1.
- Open doors are drawn as brown `|` or `-` (walls are gray). The frontier code
  first skipped all `|`/`-`, so the corridor beyond an open door was never
  explored; it cost 2 runs of "nothing left to explore" with '>' unseen.
  Fixed by colour: `str(cell.color) == "brown"`. INTERFACE (glyph colour is the
  only way to tell an open door from a wall in this display). Colour check run
  with `diag.py` (run 12, one run spent).
- "That door is closed." (travel stops next to a closed door, no_progress). A
  diagonal door gave "You see no door there." 12 times. Limited to 4 tries per
  door, then the target is marked failed. Kicks locked doors (`^D` + dir).
  Cost ~3 runs. INTERFACE/GAME unclear.

### Fighting
- Lichen F sticks to you ("You cannot escape from the lichen!"). Molds (F)
  must not be meleed; lichens must. Distinguished with the farlook text,
  which starts with the glyph letter. SELF: first version skipped every F.
- Floating eye (blue e): meleeing it is the classic blindness trap. The script
  killed one at XL3-4 without a check, and the messages show no blindness
  ("You kill the floating eye!"), so it was lucky. SELF: the fight code does not
  exclude floating eyes. Fix needed: never melee a floating eye.

### Hunger
- Hungry at T726: ate the only food ration. Hungry again at T1498 with no food.
  Eating loop bug (SELF): `eat_if_hungry` returned without time when there was
  no food, and the loop ran ~35 steps of "You don't have anything to eat".
  Fixed with a 100-turn back-off.
- At Weak (not yet reached) prayer fixes hunger. At T1498 I prayed while only
  Hungry (no prayer needed, the script's condition was wrong: it prayed when
  "Hungry" was shown... actually I prayed for "hunger" in the Hungry state
  because the check had a bug, see next run). Prayer at T~1500 was "well-
  pleased" and "Your stomach feels content", so the god fixed hunger and the
  prayer timer is now about 500-1000 turns.

### Status at run 17
- XL4, Dlvl4, T1953, HP 41/41, alive. Dlvl4 '>' not found yet.

### Death, life 1 (run 19)
- Tombstone: "Agent, 0 Au, killed by a pony". Dlvl4, XL5, T2316, max HP 44.
  Hungry at death (not the cause; it had prayed at T~1500).
- SELF, the cause: `fight_adjacent` swung up to 40 times in one loop with no
  HP check. A fog cloud, a hostile pony and a dog were all adjacent. HP went
  44 -> 0 inside one run call; the outer loop's prayer check (HP <= 1/7) never
  ran. The per-swing messages were in the log but I only read them after death.
  Cost: one life, ~2300 turns, and the seed 101 dungeon.
- Fix made after the death: the fight loop stops below 40% HP; at 40% with
  hostiles adjacent the script engraves Elbereth in the dust; prayer stays at
  1/7 HP (the only HP level the god counts as major trouble).
- Tombstone and closing: answering `n` to the death questions in a script
  (`finish.py`) reads `game.ending` cleanly. INTERFACE, cost 1 run, because
  `nhsdk run` alone does not answer the death questions.
- GAME, not verified: a fog cloud 'v' in vapor takes many swings to kill.

## Life 2: seed 102 (Valkyrie, same menus)

- Runs 20-28. Dlvl1 to Dlvl5, XL5. Tombstone: "Agent, 0 Au, killed by a rothe"
  at T3635, max HP 41, after 3635 moves (`finish.py` read it, run 29).
- Died while Fainting from hunger; a rothe finished it.
- Food: one food ration (eaten T738). Hungry at ~T2300 and again at ~T3300. The
  first prayer for hunger was at T2576 (well-pleased). The next Weak/Fainting
  came 970 turns later and the script refused to pray: the 1000-turn gap was
  my guess, not checked. SELF: I kept a gap nobody had verified and it cost
  the life. Starvation was the root cause; the rothe finished it.
- Missing food: the script ate fresh corpses only when Hungry and standing on
  them (`eat_if_hungry` walks to a kill square). Most kills left nothing edible
  or were kobolds (skipped). GAME: a Valkyrie with one ration will need about
  one corpse per 500 turns; see the next life for the fresh-corpse rule.
- Elbereth in the dust (run 26-27): it worked at 11, 13 and 15 HP (monsters
  left), but the engraving was refused once because an old engraving existed
  ("Do you want to add to the current engraving?", answered `n` now) and once
  because a "Call a scroll" line prompt opened. INTERFACE, cost 1 run.
- Descent rule: descend at XL >= depth+1. Dlvl4 at XL3 and Dlvl5 at XL5 were
  fine until hunger.
- Red mold (F, fire passive) blocked a corridor for ~330 turns of "no_progress"
  travel. Explore could not route around; the stuck detector (40 steps in place)
  was added, and red mold is now attacked at >=60% HP. INTERFACE/SELF, cost 3
  runs and 330 turns.
- Floating eye and gas spore: melee of a gas spore hit by its explosion (4d6) at
  one point; the script now leaves 'e' alone (floating eye, gas spore).

## Life 3: seed 103 (Valkyrie)

- Runs 30-37. Tombstone: "Agent, 0 Au, killed by a gnome lord", on
  "The Gnomish Mines" dungeon level 5, T1951, XL5, max HP 52. Satiated at the end, so
  hunger was not the cause.
- GAME: I took a '>' on Dlvl2-4 that was the Gnomish Mines branch. The Mines
  levels have cave walls, no rooms, and many gnomes/dwarves that are hostile to
  a human Valkyrie. My explorer did not check which staircase it took. The
  next seed should check the level: the Mines have no rectangular rooms. Cost: the
  life (about 2 levels of Mines fights).
- The death: a gnome lord with an aklys took me from 15 to 8 to 0 HP while I
  stood on Elbereth. The fight stop at 40% HP meant the script did not attack
  back, but Elbereth in the dust was re-engraved each turn and the gnome lord
  kept hitting (the `Elbereth` engraving is scuffed when a monster is attacked
  or when you fight; not checked here). SELF: at 15 HP with one weak
  opponent, fighting on would have been better than standing still. Prayer
  was not allowed at 8/52 (1/7 rule).
- INTERFACE fix (run 35): travel targets were chosen by Chebyshev distance and
  many were unreachable; each failure cost one step and a turn (48 no_progress
  calls in one run). Now the frontier is chosen by walking distance (BFS over
  known squares), which cut the failures to zero on the next run.
- INTERFACE fix: a boulder ('`') that blocks a corridor is pushed by walking
  into it (run 36 had a boulder as the target).
- Death questions: the explore script now answers `n` to them itself (after
  the run), so there is no separate finish run any more.

## Life 4: seed 104 (Valkyrie)

- Runs 38-54. Tombstone: "Agent, 0 Au, killed by a dart", Gnomish Mines,
  Dlvl4, XL4, T2399, max HP 28. Not hungry at the end (fresh corpses worked:
  "ate fresh corpse" at T212-T2363 many times).
- Dlvl3 (main dungeon) took ~1000 turns and ~10 runs to find its '>'. The
  unknown part was reached by a closed door next to a wall (opened with `o` +
  direction, a locked one kicked) and a boulder. The '>' I then took was the
  Gnomish Mines branch (GAME, the second '>' on the branch level; the
  main one was not found).
- INTERFACE: `travel` to a square next to a closed door returns "That door is
  closed." and no movement; the first version of the script retried it 40 times.
  Fixed by opening the door directly with `o`+direction (run 52).
- SELF, the death: resting (`count('s', 20)`) with a gnome lord that shoots
  arrows and darts from range. Elbereth does not stop missiles. The rest rule
  only checked adjacent monsters. Fixed after the death: no rest while any monster
  is in view, descend only at 70% HP.
- Descent at XL >= depth put me in the Mines at XL3-4. Mines levels have
  many gnomes with weapons (GAME).

## Life 5: seed 105 (Valkyrie), alive at the end of my run budget

- Runs 51-60. Dlvl1 at T2316, XL3, HP 29/29, alive. Never found the '>' on
  Dlvl1 in ~1500 turns of exploring (searches, boulders, a monster standing in
  a corridor). This is the last open problem in the explorer, not a game
  limit.
- The Dlvl1 map has two boulders that sit in corridors and a corridor square
  next to the explorer's target that a monster (probably a pet or a peaceful
  kitten, not checked with farlook) occupies. Travel returns no_progress and the
  explorer waits, then stalls at the 40-step stuck limit.
- What I tried for it: boulder pushing (`push_boulder_toward`), one-step moves
  (`greedy_step`), a hand-built path (`path_step`) and waiting (3 times per
  target). None cleared it within the budget.
- INTERFACE: `travel` returns no_progress for targets 2 or 3 squares away when a
  monster stands in the corridor, and the result gives no reason beyond the
  messages (SELF/INTERFACE, unverified in detail).

## Totals

- Lives: seed 101 killed by a pony (Dlvl4, T2316, XL5); seed 102 killed by a
  rothe while Fainting (Dlvl5, T3635, XL5); seed 103 killed by a gnome lord in the
  Gnomish Mines (Dlvl5, T1951, XL5); seed 104 killed by a dart in the Gnomish
  Mines (Dlvl4, T2399, XL4); seed 105 alive on Dlvl1 (T2316, XL3).
- `nhsdk run` calls: 60.
