# scop2 lab log

Scripts: `dive.py` (character creation + autonomous explore/fight/descend loop,
config in `dive.json`, per-character state in `state.json`, trace in `trace.txt`).

## Life 1 — seed 101
- Tried: first version of dive.py: frontier exploration by own BFS + step-by-step moves,
  attack any adjacent letter by moving into it, pray at low HP.
- Ended: killed by a grid bug, Dlvl 4, XL 3, T726. The bot kept "attacking" the
  peaceful shopkeeper (bumping a peaceful shopkeeper gives "You do not owe X anything",
  no Really-attack prompt) while a grid bug chewed it down.
- SELF: assumed a peaceful always triggers "Really attack?" -> fixed by farlook (`look`)
  before attacking an adjacent monster. Cost: 1 life, ~2 runs.

## Life 2 — seed 102
- Fixed peaceful check; added Elbereth rest when low HP and prayer used.
- Ended: killed by an Uruk-hai, Dlvl 7, XL 3, T988, while fainting from hunger.
- SELF: eat() never found the food ration (bug, see life 3) -> starved. Also dove
  to Dlvl 7 at XL 3 (too fast). Added pacing: descend only if depth < XL+2, or after
  600 turns on a level, or HP>=70%; dash from T4300.

## Life 3 — seed 103
- Ended: killed by a newt while fainting, Dlvl 4, XL 2, T1178. Hunger again.
- SELF/INTERFACE: `menu_rows()` text has no item letter ("an uncursed food ration");
  the letter is `row.letter`. My parser looked for "d - ..." text. Cost: 2 lives.
  Added corpse-eating after kills of safe monsters.

## Life 4 — seed 104
- Food letter bug #2: substring "pear" matched "spear" -> picked the spear as food. Fixed
  with a word-boundary regex (SELF, 1 run).
- Mines detection via ^O overview works: went down the Mines stairs on Dlvl3, saw
  "The Gnomish Mines: Level 4 <- You are here", went back up and took the other '>'.
- Ate the ration (interrupted twice by a cave spider, resumed), prayed for Weak at T1615
  (fixed hunger), mountain nymph stole shield and dagger on Dlvl7.
- Ended: killed by a dog while fainting from hunger, Dlvl 7, XL 5, T2557. Prayer gap
  was 1000 turns, so no prayer at T2511. GAME/SELF: one ration + one prayer is ~1600
  turns of food; need more food. Added: pick up food from the floor, walk over '%'
  squares while exploring, prayer gap 800.

## Life 5 — seed 105
- Bot walked toward '%' items inside a shop; the shopkeeper blocked the door and each bump
  ("You do not owe Kabalebo anything.") took a turn: ~1000 turns lost (SELF). Fixed: a
  monster that blocks a step is avoided by BFS for 40 actions; a target that fails 4 times
  is given up.
- Then never found '>' on Dlvl 4: the search fallback reset its counters and kept
  searching the same nearest spots from T1600 to T5000 (SELF, ~3400 turns, 1 run).
  Rewrote it: score spots by times searched, distance, unknown area nearby, dead-end bonus.
- Got lycanthropy from a werejackal (became a jackal later). Added: pray when "You feel
  feverish" was seen.
- Ended: cap (T5005), Dlvl 4, XL 2. Abandoned.

## Life 6 — seed 106
- Search fallback ping-ponged between two neighbouring candidate spots (score depended on
  distance) for ~1300 turns on Dlvl3 (SELF). Fixed by committing to a search target.
- Ended: killed by an invisible gnome lady (hits for 8-13), Dlvl 5, XL 4, T1943. HP went
  20 -> 7 -> 0; prayer threshold (HP<1/7) never reached. Changed: Elbereth at HP<35%
  regardless of prayer; pray only when HP<1/7 or <6 (GAME: that is what counts as major trouble).

## Life 7 — seed 107
- First decent life: Dlvl 9, XL 6 (milestone), T4126. Two prayers for low HP both worked
  ("starts to attack you, but pulls back" during prayer). Elbereth rests worked several times.
- Ended: killed by a horse (two kicks+bites per turn, ~15 HP/turn) right after a prayer
  restored full HP. GAME: fast double-attackers outpace a fixed HP% threshold. Now Elbereth
  triggers when hp - 2*last_damage < 30% too, and re-engraves when hit while resting.

## Life 8 — seed 108
- Lost shield (AC10). Lots of Elbereth rests. Food ran out; prayed for Weak twice.
- Ended: killed by a rothe, Dlvl 6, XL 6, T3599. GAME: in this version a monster that
  "turns to flee" from Elbereth still attacks when adjacent; the bot sat on Elbereth and
  re-engraved every few turns while being bitten. Now: fight back whenever hit while on
  Elbereth; re-engrave at most every 10 turns.

## Life 9 — seed 109
- Stuck on Dlvl 4 from ~T600 to the cap with both '>' (main + Mines) in view.
  Causes, all SELF: (1) floating eyes blocked the corridor and the BFS refuses to path
  through 'e' -> added clear_eye (throw dagger / wait / finally melee); (2) the "bad
  cell" set was permanent and contained the '>' itself -> now expires every 300 turns
  and never holds stairs; (3) dagger filter excluded "(alternate weapon; not wielded)"
  because it contains "wielded"; (4) the hero standing on an open door hides the door,
  so BFS planned diagonal moves out of a doorway, refused silently with no time passing
  (GAME: the "can't move diagonally out of an intact doorway" message only appears with
  mention_walls). Now door cells are remembered, and a quiet failed diagonal marks both
  cells no-diagonal. Cost: ~4400 turns, 4 runs.
- Ended: cap, Dlvl 4, XL 5. Abandoned.

## Life 10 — seed 110
- Food bug #3: "2 orange gems" matched the food word "orange" -> 560 eat attempts on a
  gem with no time passing (SELF, 1 run). Now only items under the "Comestibles" header count.
- Ended: killed by a quivering blob + giant ants, Dlvl 7, XL 5, T1946.
- Strategy change: progress is mostly depth, a death keeps the depth reached, and
  monster generation difficulty grows with (depth + XL), so a low-XL dive is the faster way
  down. From life 11: pure dive (no XL gating), descend when HP>=60%, and use '>' as an
  escape when in danger on the stairs.

## Life 11 — seed 111
- Pure dive: Dlvl 6 by T792 at XL 3, killed by a rabid rat at T842 (HP 31 max). Elbereth x4 and a
  prayer did not save it. Lesson: exploring at half HP is the killer. Added a long rest: below 60% HP
  (no hostile adjacent) engrave Elbereth and search in 20s until 90%; descend only at >=85%.

## Life 12 — seed 112
- Pure dive with rests: Dlvl 9 by T1272 at XL 4. Killed by an ape at T1349 right after an
  Elbereth rest ended at 75% HP. No prayer used: GAME: low HP counts as major trouble only at
  HP<=5 or HP<=max/7, and an ape does ~8-15 a turn, so the window is easy to skip over.
  Raised rest thresholds: rest below 75%, until 95%.

## Life 13 — seed 113
- Pure dive reached Dlvl 5 at T366 still XL 1 (16 HP); killed by a wererat at T549.
  Pure dive is too fragile at XL 1-2. Next: hybrid, depth < XL+3 allowed, or after 400 turns
  on a level; dash (no gating, no long rests) from T3500.

## Life 14 — seed 114
- Hybrid gating. Dlvl 5 at T388 (XL 3) and walked into a throne room full of gnomes, a gnome
  queen and a bugbear; one prayer worked, then killed by a bugbear at T422.
- Main-dungeon results so far: Dlvl 4-9, deaths at XL 1-6. Trying the Gnomish Mines next:
  Minetown and Mines' End are two milestone rungs and Mines' End is Dlvl 10-13. Mines mode:
  on Dlvl 2-4 explore fully unless the overview (^O) lists the Mines stairs for this level;
  descend; if the overview shows we went down the main stairs while the branch was known,
  go back up and exclude those stairs.

## Life 15 — seed 115 (mines mode)
- Never saw the Mines stairs on Dlvl 2-4 (exploration incomplete), so went on in the main dungeon.
- Ended: Dlvl 6 graveyard (zombies + fox), XL 3, T1669; second prayer (1100 turns after the first)
  failed: GAME: the timeout after a successful prayer is random (rnz(350)) and can exceed 1000.
- Next: "full_explore" policy: descend only when no frontier is left (or 500 turns on the level),
  and never deeper than XL+2 unless 1000 turns on the level; dash from T3500.

## Life 16 — seed 116 (mines + full explore)
- Searched for hidden passages inside a shop; a large mimic grabbed the hero. The fight choice
  took the last adjacent monster (a gecko) instead of the mimic holding us, and plain movement
  toward a gecko that had moved gave "You cannot escape from the large mimic!" (SELF).
- Ended: killed by a large mimic, Dlvl 3, XL 2, T1066.
- Fixes: attack with the F prefix; prefer the monster whose farlook says "holding you";
  a shop (any "for sale"/"Welcome to" message) is flood-marked and never entered or searched.

## Life 17 — seed 117 (mines + full explore)
- Web trap is drawn '"' (same as an amulet), and my BFS took it as an object: "Really step into
  that web?" got cancelled forever (GAME/SELF). Now any "Really ...?" on a step is answered n and
  the square marked bad. A floating eye blocked a corridor again (no dagger: thrown earlier).
- Ended: killed by a hill orc, Dlvl 4, XL 5, T4741. full_explore made it far too slow.
- New: stair retreat. When in danger (or below the rest threshold) and the up stairs are within
  15 steps, walk there ignoring monsters, go up, rest on the '>' above to 90%, come back down.

## Life 18 — seed 118 (mines + stair retreat)
- Mines mode worked: saw "Stairs down to The Gnomish Mines" on Dlvl 3, took them, "IN MINES (wanted)".
- Ended: killed by a gnome (gnome lord + gnome with aklys), Gnomish Mines Dlvl 4, XL 3, T735.
  SELF: the bot started eating (Hungry) with a gnome lord adjacent; eating was interrupted while
  HP went 23 -> 12 -> 0. Now it only eats with no hostile adjacent (unless Weak).

## Life 19 — seed 119
- Main dungeon (Mines stairs not seen), Dlvl 6 at T1575, XL 4. 16 Elbereths, 1 prayer.
  Stair retreat never fired (the '<' was always more than 15 steps away when trouble came).
- Ended: killed by a centipede, Dlvl 6, XL 4, T2080.

## Life 20 — seed 120
- SELF bugs in the new stair retreat: (1) used the long-rest flag before it was updated, so it
  "retreated" at full HP and bounced up/down ~90 times; (2) a remembered '<' position was wrong
  and pressing '<' there did nothing, ~980 idle retreat ticks. Fixed both (check depth after '<',
  forget the square). Cost: 1 life (killed by a gnome on Dlvl 2, XL 4, T1229), 1 run.

## Life 21 — seed 121
- Dlvl 4 at T1178, XL 4. A magic trap blinded the hero and summoned monsters next to a door;
  killed by a sewer rat while blind, T1189 (GAME, bad luck).
- Review of 21 lives: deaths come at T500-2100 whether the bot gates descent on XL or not, so
  gating buys little survival and costs depth. Going back to the pure dive (no XL gate) in the
  main dungeon, keeping Elbereth, prayer, stair retreat and rests.

## Life 22 — seed 122 (pure dive)
- Dlvl 5 at T834 still XL 2; a giant bat (speed 22) killed it at T855 even after a good prayer.
  SELF: "flee to the stairs" with a fast monster adjacent only hands out free bites. Now the bot
  flees only when no hostile is adjacent. Also: explore Dlvl 1-3 fully (up to 700 turns each) for
  XP before the dive.

## Life 23 — seed 123 (explore 1-3, then dive)
- Mines detection sent it back up once. Dlvl 8 at T1606, XL 5. Stair retreat worked once (rested
  21 -> 48 on Dlvl 7's '>' and came back). Second retreat at 13/55 with a dog adjacent: the dog
  followed up the stairs and killed it on Dlvl 7, T1775 (GAME: adjacent monsters follow on stairs).

## Life 24 — seed 124
- Dlvl 4 took ~2200 turns (T1241-3436): '>' behind hidden doors, found by search at T2499 and
  T2900. Then Dlvl 5, many Elbereths, killed by a dingo at T3572, XL 5. Food: ate 4 found items, one
  Weak prayer.

## Life 25 — seed 125
- Went down the Mines stairs on Dlvl 2; "IN MINES: going back up" was only a flag acted on in the
  next loop pass, after the hero had stepped off the '<' to fight a gnome; the '<' press then did
  nothing (SELF). Killed by a gnome with an aklys, Mines Dlvl 3, XL 1, T442. Now it goes up at once,
  while still standing on the '<'.

## Life 26 — seed 126
- Mines bounce fixed and worked ("branchfix"). Dlvl 7 at T1116, XL 4.
- A wererat summoned rats; on "You feel feverish" the bot prayed at once (HP 21/37, not low) to cure
  lycanthropy, which used up the prayer; HP then fell 21 -> 5 -> 0. Killed by a sewer rat, T1201.
  SELF: now the lycanthropy prayer waits until no hostile is adjacent.

## Life 27 — seed 127
- (One `nhsdk run` was spent on a mypy failure: SELF, 0 turns.)
- Dlvl 8 at T2038, XL 4. Stair retreat rested 23 -> 40 on Dlvl 6 and ate there. Retreated again at
  30/44 with hill orcs adjacent; they followed; killed by a hill orc on Dlvl 7, T2072.

## Life 28 — seed 128
- Mines bounce OK. Dlvl 5 at T1108, XL 4; killed by a pony at T1356 after one prayer and 6 Elbereths.
- Noticed "You feel more confident in your fighting skills" in earlier traces and the bot never used
  #enhance (GAME/SELF). Added: #enhance the first offered skill when that message appears.

## Life 29 — seed 129
- Dlvl 2 took ~700 turns (hidden '>' + idle "tosearch:nopath" ticks), Mines bounce on Dlvl 2,
  Dlvl 5 at T1796, killed by a small mimic at T1908, XL 3.

## Life 30 — seed 130
- Killed by a rolling boulder trap on Dlvl 2 at T446, XL 1, 16 HP (GAME, bad luck).

## Life 31 — seed 131
- Full exploration of Dlvl 1-3 met only ~10 monsters: still XL 1 at T833. Killed by a wand on
  Dlvl 4 at T842 (16 HP max).

## Life 31 note
- Death cause: kicked open a locked shop door after reading "Closed for inventory" in the dust; the
  shopkeeper zapped a wand (GAME). Now: no kicking doors on a level where that engraving was read.

## Life 32 — seed 132
- Mines bounce, #enhance spear worked, stair retreat rested 29 -> 55. Dlvl 7 at T2389, XL 5.
- Ran out of food; Weak prayer at T2724 used the prayer. A rope golem choked it at T2870: the
  Elbereth failed ("You can't reach the ground") and the Elbereth-rest loop alternated search and
  attack while being hit (SELF). Now: on the Elbereth square, always attack an adjacent hostile.

## Life 33 — seed 133
- Dlvl 5 at T1556, stuck there ~1300 turns (floating eye in a corridor: the thrown dagger killed it
  at T2853). Then walked into a second, unseen floating eye: frozen, killed by a coyote at T2906, XL 5.

## Life 34 — seed 134
- Never left Dlvl 1: the '>' sat in a closet whose only approach squares were known traps ('^'),
  and the BFS never paths through traps (SELF, 5000 turns, 1 run). Survived on four Weak prayers.
  Ended: cap, Dlvl 1, XL 4. Fix: if no trap-free path to '>' exists, walk through traps (answer y to
  "Really step onto...?" in that walk, except webs).

## Life 35 — seed 135
- Mines bounce on Dlvl 2, then stuck on Dlvl 3 from ~T700 to the cap: tiny known map, 287 search
  rounds found nothing, three Weak prayers kept it fed. Ended: cap, Dlvl 3, XL 4. Abandoned.
  (Two debug runs to inspect the BFS, one of them failed mypy: SELF, 2 runs.)
- New: if stuck more than 800 turns on a main level and the Mines stairs on the level above are
  known, go up and take the Mines instead.

## Life 36 — seed 136
- Best life: Dlvl 11 at T3808, XL 6. Stair retreat used twice, "walk through traps" reached a '>'
  on Dlvl 10. Shield and dagger lost along the way. Killed by a plains centaur on Dlvl 11 at T4168
  (prayer at HP 5 did not save it).

## Life 37 — seed 137
- Dlvl 9 at T2641, XL 5. Stair retreat saved it twice on Dlvl 7 (7/39 -> 39/39). Killed by a jaguar
  on arrival at Dlvl 9, T2650.

## Life 38 — seed 138
- Mines bounce OK; Dlvl 5 at T1271, XL 3. Engulfed by a fog cloud; the hero is not drawn as adjacent
  to anything, so the bot "rested" inside it until it died (T1495). SELF/GAME. Now: engulf messages
  ("laden with moisture", "The exit?", "engulfs you", ...) make it attack (F h) for 3 turns.

## Life 39 — seed 139
- Dlvl 7 at T1562, XL 3; two stair retreats on Dlvl 6 worked. Killed by a rothe on Dlvl 7 at T1602.

## Life 40 — seed 140
- Mines bounce OK. Dlvl 8 at T1524, XL 4. Retreats worked twice; killed by a fire ant at T1658 after
  a prayer at HP 4.

## Life 41 — seed 141
- Dlvl 4 at T964, XL 2; a kobold lord with a wand of striking killed it at T1033 (GAME, 23 HP max).

## Life 42 — seed 142
- A floating eye sat on the '>' path on Dlvl 4 for ~50 turns (no dagger left to throw; it moved off).
  Dlvl 6 at T1562, XL 4. Killed by a magic missile zapped by a dwarf at T1686.

## Life 43 — seed 143
- ~680 idle "tosearch:nopath" ticks on Dlvl 5 (actions only, little game time); Dlvl 9 at T2925, XL 5.
  Two stair retreats and a prayer upstairs. Killed by an owlbear on Dlvl 9 at T3165.

## Life 44 — seed 144
- Mines bounce OK; back on Dlvl 3 searching for a hidden '>'. Walked into a floating eye that had
  moved onto the planned path (walk_path only re-checked for hostiles it would fight, and it skips
  'e'), was frozen and killed by a goblin at T1559, XL 4 (SELF; same as life 33). Fixed: never step
  onto a square showing an 'e'.

## Life 45 — seed 145
- The walk-into-eye fix first failed to apply (my patch's assert failed but the run went on), applied
  before the second run. Mines bounce OK, Dlvl 6 at T1863, XL 5; a floating eye blocked a corridor for
  ~60 turns (no dagger left). Killed by a kitten at T2657.

## Summary after 45 lives (74 `nhsdk run` calls)
- Mean progress ~0.041 per life; XL 6 reached in 3 lives (107, 108, 136); best Dlvl 11 (seed 136).
- What helped most: stair retreat (rest on the level above), Elbereth, one low-HP prayer, walking
  through traps to a '>', the Mines bounce, never entering shops.
- Biggest remaining problems: weak melee at XL 2-5 (spear, AC 6) against fast or multi-attack
  monsters; levels whose '>' is behind hidden passages; floating eyes in corridors.
