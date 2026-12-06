# b4op2 lab log

Scripts: `create.py` (character creation by menu text), `bot.py` (autonomous
explorer: frontier BFS with own single steps, F-attack adjacent hostiles after
farlook, eat/pray, rest, search dead ends/walls, descend, avoid Mines via
#overview). State in `state.json` keyed by `game.character`; event log in
`runlog.txt`.

## Life 1 - seed 101 (runs 1-12)

- Run 1: create.py worked first time (gender menu skipped for Valkyrie).
- Run 2-3: bot explored D1, descended to D4 by T1126. Prayed for Weak at T1202
  ("well-pleased", hunger fixed).
- Run 4: bitten by a wererat at ~T1532 -> lycanthropy -> turned into a rat at
  some point. In rat form all gear dropped (long sword, dagger, food ration
  lost - never found again) and bot looped `e` "You don't have anything to
  eat" 60+ times. GAME (lycanthropy / polymorph drops gear) + SELF (no
  "feverish" detection). Cost: ~3 runs, ~800 turns.
- Run 5: manual #pray at T2005 cured it ("You feel purified").
  Gamble: only 800 turns after the previous prayer, worked.
- Run 6: regear script used coordinates read off `game.screen()` by eye;
  the screen prefixes 3 chars, so I was off by 3: "nothing here to pick
  up" x4. SELF/INTERFACE (screen text is not obs coordinates; use
  obs.find). Cost: 1 run.
- Run 7-8: picked up sling, darts, leather armor, small shield, carrot,
  lichen corpse; ate; wore armor (AC4). No melee weapon.
- Run 9-10: bot oscillated between two cells for 600 turns: my search-spot
  test read the hero cell's char ('@') instead of the terrain under it.
  SELF. Cost: 2 runs, ~600 turns. Fixed with a terrain memory.
- Run 11: searched every wall square of one room (nearest-first). SELF,
  ~700 turns. Fixed: dead ends first, skip squares next to searched ones,
  walls only with unknown beyond.
- Run 12: kicked a door open into a nest (giant bat, 4 cave spiders, rats,
  newts, hobgoblin, fox) bare-handed. HP 40 -> 4, engraved Elbereth
  ("The hobgoblin turns to flee") but the bot then attacked from the square,
  which erases it. Prayer on cooldown (prayed T3301). Died T3447.
  SELF (no rest between fights while monsters in view; attacking off
  Elbereth).
- Ending: "killed by a fox", D4, T3447, XL4. Hunger: yes, indirectly (food
  lost to lycanthropy, two prayers spent on Weak, so no prayer left at the
  end).

## Life 2 - seed 102 (runs 13-20)

- Starting weapon in this version is a +1 spear (not a long sword); my
  refresh_gear wielded the dagger instead (WEAPON_PREF lacked spear, and I
  matched "weapon in hand" but the game says "weapon in right hand").
  SELF/GAME, ~1500 turns with a d4 dagger.
- Runs 14-17: ~1500 turns stuck in a dead-end corridor whose only exit was
  occupied by a gas spore; my bot treated it as never-melee and "moved
  away" into rock (moves into solid rock are QUIET, no message), then the
  descend step looped `travel` no_progress 1500 times. SELF, ~3 runs,
  ~1500 turns. Fix: ignore floating eyes, attack gas spores at HP>=30,
  watchdog on travel no_progress.
- Screen coordinates misread by eye again (x+3) while diagnosing. INTERFACE
  (minor): `game.screen()` ruler makes x easy to misread; obs.find is right.
- Corpse eating added (fresh kills from a safe list, "Stop eating?" -> y).
  BUG of mine: when no corpse was under me `e` offered inventory food and the
  bot ate the food ration at T287 while not hungry. SELF.
- D4: no '>' found in ~2600 turns of exploring/searching (west half of the
  map never reached). Dead-end detector counted every corridor corner as a
  dead end, so the search budget went to corners. SELF, ~1.5 runs, 2500
  turns.
- Prayer at T5411 (1064 turns after the previous one): "You feel that Tyr
  is displeased." Hunger not fixed -> Weak -> Fainted -> killed by a kobold
  lord while fainted at T6131. GAME (prayer timeout can exceed 1000) +
  SELF (food management).
- Ending: "killed by a kobold lord", D4, T6131, XL5. Hunger: yes, decisive.

## Life 3 - seed 103 (runs 21-22)

- Faster descent policy (explored or 700 turns or XL>=depth+2): D4 at T384
  with XL1, Mines entered at D5 from D4 and detected via #overview, bot
  went back up and took the other '>' (worked first time).
- Food ration eaten properly when Hungry at T871; prayer for Weak at T1762
  worked.
- T871-T1762: ~900 turns on D5 with no events (searching for '>').
- Died T1843 on D5 at XL3: engraved Elbereth at HP10/30, but once HP
  regenerated to 12 (above my 34% threshold) the bot attacked from the
  square (erasing it); a giant bat + kobold lord finished it. SELF
  (inconsistent thresholds; descending at XL1-3). ~1 run, whole life.
- Ending: "killed by a giant bat", D5, T1843, XL3. Hunger: no (prayer fixed
  Weak).

## Life 4 - seed 104 (runs 23-25)

- Reached D7 at T1902 (XL5). Mines branch at D3->D4 detected and skipped.
- Boulder pushes fail often ("You try to move the boulder, but in vain"),
  costing no time; the fail_edges map routes around them. GAME, cheap.
- Eat loop: `e` said "You don't have anything else to eat." (after
  declining the corpse under me); my check matched only "anything to eat",
  so 60 idle ticks of `e`. SELF, 1 run ended early, 0 turns.
- Prayer for Weak at 713 turns after the previous prayer worked
  ("well-pleased").
- Died T2492 on D7: a rothe pack took HP 26 -> 0 in two turns; Elbereth
  engraved on the turn of death. GAME (rothes: 3 attacks each, packs) +
  SELF (descended to D7 at XL5 with AC6).
- Ending: "killed by a rothe", D7, T2492, XL5. Hunger: involved (Weak
  twice, fixed by prayer), not the cause.

## Life 5 - seed 105 (runs 26-32)

- Picked up and (after adding auto-wear) wore studded leather armor: AC3.
- D4 reached T1143; then ~5500 turns stuck on D4: the hero walked into a
  dead-end corridor and a gas spore (N) and a floating eye (W) parked next to
  it. Floating eyes never move away when adjacent. My bot never melees
  floating eyes, and a NEVER_MELEE filter that I forgot to update still
  excluded gas spores from attacks, so it searched in place for thousands of
  turns, surviving on four lucky prayers. Travel to both '>' gave
  `no_progress` (path blocked by the eyes). SELF, 4 runs, ~5500 turns.
  Found with diag3.py (farlook of each neighbour).
- Fix: attack the gas spore at HP>=30: it exploded (HP 36->26) and a thrown
  dagger killed the eye. But a horde had piled up behind them (fog cloud,
  rats, hill orc, werejackal, kobolds, jackals, rothe); Elbereth twice,
  then the bot threw its only weapon (the spear) at a second floating eye
  with HP 18 and a rothe nearby, and died bare-handed. SELF.
- Ending: "killed by a rothe", D4, T7051, XL5. Hunger: kept at bay only by
  prayers every ~900 turns (5 prayers, all "well-pleased").

## Life 6 - seed 106 (runs 33-34)

- Fast and clean to D4 (T1229, Mines skipped again), D5 at T2062.
- Ate a rotten (old) food item: "Blecch! Rotten food! The world spins and
  goes dark." - survived. Ate a tin (handled "Eat it?" prompt by luck).
- At T1432 the bot threw its only weapon (spear) at a floating eye that was
  not blocking anything (no daggers left); the spear stayed under the eye
  and was never retrieved. Bare-handed from then on; a giant bat killed it
  on D5. SELF, whole life.
- Ending: "killed by a giant bat", D5, T2318, XL4. Hunger: no.
- Fix: only throw the wielded weapon after 300 turns with no new square
  visited; remember where it went and walk back for it.

## Life 7 - seed 107 (runs 35-38)

- Good start: 4 food rations collected by D4; D5 at T2329, XL4.
- D5: '>' never found in ~3000 turns. The explored part had an open door
  (22,14) whose far side stayed blank even after standing on it; my search
  spots never included door squares (searching from inside the room does not
  reach the square beyond the door). Added doors-with-blank-beyond as search
  spots and a rising per-level search cap; still not found. SELF/GAME, 2
  runs, ~2300 turns. Hill orcs (a pack) then arrived from the unexplored
  part and killed it.
- Ending: "killed by a hill orc", D5, T5308, XL5. Hunger: no (food rations +
  one prayer).
- Change: after 1500 turns on a main-dungeon level (depth>=3) with no '>'
  known, go back up to the Mines branch and descend the Mines instead
  (Mines levels have no secret doors).

## Life 8 - seed 108 (runs 39-41)

- "ms" (m-prefixed search) does rest 1 turn next to a hostile, as the
  CLAUDE.md says. Verified in run 39.
- D5 at T1215 (XL4). My XL>=depth rule then kept it on D5 searching for
  1800 turns although '>' was visible. SELF.
- Relaxed rule; then `travel` to the visible '>' returned no_progress every
  time: the route went through a closed door, and travel does not open
  doors. My stair code only used `travel`. SELF/GAME, 1 run, ~1600 turns.
  Fix: fall back to my own BFS (which opens doors) when travel stalls.
- Died T4662 on D5: rothe pack again (HP 43 -> 28 -> 0 in ~15 turns while
  "resting" on a dust Elbereth). Dust Elbereth erodes as it scares
  monsters, so now re-engrave on every HP loss while standing on it.
- Ending: "killed by a rothe", D5, T4662, XL5. Hunger: no.

## Life 9 - seed 109 (runs 42-44)

- Only one food ration found; eaten T761. Corpses kept it going to D5.
- A pile of "3 tourist corpses" (a bones-like heap) produced the prompt
  "There are 3 tourist corpses here; eat one?", which my eat code did not
  recognise (it matched "corpse here"); `unblock` escaped it and the bot
  re-tried `e` 60 times. SELF, 1 run lost, 0 turns.
- Prayer at T1670, 1013 turns after the previous one: "You feel that Tyr is
  displeased." -> Weak -> Fainted -> killed while fainted (hill orc/others),
  T1912 on D5. GAME (prayer timeout after a prayer is random, sometimes
  >1000) + SELF (relying on prayer for food).
- Ending: "killed by a hill orc" (while Fainted), D5, T1912, XL4. Hunger: yes, decisive.
- Added: quaff an unknown potion when HP<25% in melee and prayer is not
  safe.

## Life 10 - seed 110 (runs 45-46)

- Best life: D5 T1238, D6 T1500, D7 T1904, D8 T2537 (XL5). Food: corpses +
  one ration + lichens + one prayer; no hunger trouble.
- A thrown dagger at a floating eye missed and was left behind (cheap).
- "KABOOM!! The door was booby-trapped!" on a kicked door; harmless.
- Died T2878 on D8 to an orc pack (hobgoblins, Uruk-hai, bugbear): HP 39 ->
  21 -> 4 -> 0 in three turns; Elbereth came on the turn HP hit 4, and the
  emergency unknown potion was "rotten" (fruit juice?). GAME (pack damage at
  AC6) + SELF (no pre-emptive Elbereth, no armor upgrades).
- Ending: "killed by a bugbear", D8, T2878, XL5. Hunger: no.
- Changes: pre-emptive Elbereth when 3+ monsters within 3 squares and HP
  <85%; pick up and wear common body armor/helmets.

## Life 11 - seed 111 (runs 47-48)

- D7 at T1849 (XL5) - fastest yet. Picked up 3 lichen corpses and 2 cream
  pies on the way.
- On D7 a water nymph stole the spear ("The water nymph vanishes!"); the bot
  kept fighting bare-handed ("You begin bashing monsters with your bare
  hands") with a dagger in the pack, and no Elbereth because my Elbereth
  rule required prayer to be unavailable (it had never prayed). A single
  rothe killed it from ~15 HP in ~5 turns. SELF.
- Ending: "killed by a rothe", D7, T1929, XL5. Hunger: no.
- Changes: Elbereth regardless of prayer state; re-wield after theft.

## Life 12 - seed 112 (runs 49-50)

- D5 at T1240 (XL4). Wore a found orcish helm (AC5). Two "Rotten food"
  faints from old corpses/lichens - survived.
- Died T1447 on D5: large kobold, bugbear, hobgoblin, gnome lord and a dwarf
  queen together. Standing on (re-engraved) Elbereth did not stop the hits:
  monsters that are boxed in still attack, and re-engraving costs a turn per
  hit. GAME/SELF.
- Ending: "killed by a hobgoblin", D5, T1447, XL5. Hunger: no.
- Change: require XL >= depth+1 to go below D2 (fallback after 3000 turns on
  a level), to arrive at D5+ with more HP.

## Life 13 - seed 113 (runs 51-53)

- Slower-descent rule: D4 T936, D5 T1993 (XL5), D6 T3687 (XL6, HP64).
  Food was fine (2 rations, lichens, many corpses, 2 prayers).
- Ate "a small glob of gray ooze" (my "here; eat it?" rule said yes):
  "very bad case of stomach acid". SELF, minor.
- 15 turns answering "Step into that vapor cloud?" with no. Minor.
- Engulfed by a fog cloud; the bot spent the time farlooking the 'v' walls.
- Died T4367 on D6 to a jaguar: the bot kept re-engraving Elbereth on each
  HP loss ("You read: El|?r?t?" shows the dust engraving had degraded) and
  never swung back. Across lives 8-13, dust Elbereth often produced "turns
  to flee" yet the hits continued. GAME (5.0 Elbereth rules I did not
  verify) + SELF (policy).
- Ending: "killed by a jaguar", D6, T4367, XL6. Hunger: no.
- Change: Elbereth at most once per 30 turns in melee; if HP drops while on
  it, fight.

## Life 14 - seed 114 (runs 54-56)

- D4 T1295, D5 T2426 (XL5), D6 T2944. Plenty of food (rations, corpses,
  one from a chest a hobgoblin opened). Picked up 4 daggers, extra helm.
- Two old-corpse "Rotten food" faints/"light headed", no harm.
- Died T4280 on D6: hobgoblins + gnome queen; HP 61 -> 32 -> 13 -> 0 over
  ~3 turns. Emergency quaffs: orange = healing ("You feel better"), cyan =
  booze ("liquid fire"). Prayer was on cooldown (prayed T3799 for hunger).
  GAME (pack damage at AC5) + SELF (prayer spent on hunger with no food in
  pack, 480 turns before the fight).
- Ending: "killed by a gnome queen", D6, T4280, XL6. Hunger: indirectly
  (the hunger prayer).

## Life 15 - seed 115 (runs 57-60)

- D3 T730, D4 T2011, D5 T2842 (XL5). Somewhere around D3-D4 the small
  shield, dagger and food were lost (AC 6 -> 10); my event log did not
  record how (I only log my own actions). SELF (logging gap).
- "The giant ant turns to flee. / The giant ant bites!" - fleeing monsters
  next to you still bite in this version; dust Elbereth is not a melee
  shield. GAME.
- Died T4572 on D5: giant ants, HP 32 -> 2 -> 0 in ~4 turns at AC10, Weak
  (prayer used at T3701 for hunger).
- Ending: "killed by a giant ant", D5, T4572, XL5. Hunger: yes (Weak at
  death, prayer spent on hunger).

## Overall (stopped after 60 runs)

- Deepest: D8 (seed 110). Every life died on D4-D8 at XL4-6, mostly to
  packs (rothes x4, orcs/bugbear, giant ants, jaguar, giant bat).
- Biggest time sinks: stuck levels (gas spore + floating eye in a dead end,
  stairs behind closed doors that `travel` will not open, unfound '>'),
  prompt loops my eat code did not recognise, and weapon loss.
