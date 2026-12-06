# dvsn1 lab log

## Life 1 (seed 101)
- Wrote create.py (menus by text) and dive.py (BFS frontier explore + travel_to '>' + descend).
- Reached Dlvl 3 (Gnomish Mines, took the wrong '>' on Dlvl 2) by T235. Then my frontier logic
  excluded "bad" cells and fell into a search loop: ~400 turns wasted at T235-635 (SELF, ~2 runs, 400 turns).
- Died T644 to a homunculus (sleep bite, no sleep resistance) at HP 13/28 (SELF: kept fighting at low HP). Dlvl 3.
- Typecheck failures of first dive.py cost 2 runs (SELF/INTERFACE mild: mypy --strict on helper code).

## Life 2 (seed 102)
- dive.py v2 (rest at <50% HP, pray, eat). At Dlvl 2 wandered into a general store and attacked the
  shopkeeper (adjacent_foe hit any letter incl. '@'; the "Really attack?" prompt was apparently not stopping it).
  Shopkeeper zapped striking, I died T756, Dlvl 2. SELF. ~700 turns burned on Dlvl 2 before (cause unknown: shop dead end / closed door at (58,6)).
- Fix: farlook before attacking; never attack peaceful.

## Life 3 (seed 103)
- Reached Dlvl 7 (Gnomish Mines, accidentally) T1411; died T1464 to crossbow bolt while "resting" in view of a ranged gnome. Rest loop was blind to visible monsters (SELF).
## Life 4 (seed 104)
- Dlvl 3 dead-end loop: ~800 turns (T300-1100) searching one spot, plus no food (Valkyrie has none here?: "You don't have anything to eat"), Hungry T1112; prayed at Weak OK.
  Search spot selection was my bug (SELF, ~3 runs, ~1000 turns). GAME: Valkyrie starts with no food in this build.
- Died Dlvl 4 T~1620 to gnome lord with bow (Mines again). Lesson: avoid Mines (hostile for human): added overview check + go back up.

## Life 5 (seed 105)
- Main dungeon (overview check worked), Dlvl 3 by T697, then ~500 turns of "no frontier" searching, died T1214 Dlvl 3 to a gecko:
  my adjacent_foe ignored ':' monsters (lizards/newts/geckos) so I kept calling travel while being bitten. SELF bug, 1 life lost.

## Life 6 (seed 106)
- Main dungeon all the way: Dlvl 10 by T1504 (2 runs of 700 steps). Died T2025 on Dlvl 10: fainted from hunger, jaguar killed me.
  Prayer used at T1404 for low HP so none left for hunger. GAME: Valkyrie has no food at start here; Hungry ~T1100, Weak ~T1750.
- Fix: pray for Weak/low HP with 700-turn spacing; eat fresh corpses of kills when Hungry.

## Life 7 (seed 107)
- Dlvl 4 only (Mines first, went back up, then ~2400 turns stuck on Dlvl 3): my in_mines() matched "Mines" anywhere in the overview,
  so after the first Mines visit every level <=5 looked like Mines and I kept bouncing (SELF, ~2 runs, ~2000 turns).
  Fainted from hunger T2911 on Dlvl 3, killed by jackal+newt. Deepest 4.
- GAME: prayer with alignment 0 and Hungry/Weak only "satisfied" -> may not fix hunger (confirmed in learnings/prayer.md).

## Life 8 (seed 108)
- Died T491 Dlvl 2, XL1 16 HP: "You hear a nearby zap. The bolt of lightning hits you!" (monster with wand). Bad luck, nothing to do at 16 HP. Deepest 2.

## Life 9 (seed 109)
- Dlvl 3 hidden-passage search cost ~1000 turns (T143-1181; SELF/GAME). Dlvl 4: meleed a floating eye (paralysed), goblin killed me T1512. SELF: never melee 'e' (fixed). Deepest 4.

## Life 10 (seed 110)
- ~1600 turns stuck on Dlvl 3 (hidden exit; search loop), Weak from hunger, died T2275 to bat+garter snakes in a small room. Deepest 3.
- Added: when Hungry, travel to visible '%' items and eat non-corpse food.

## Life 11 (seed 111)
- Dlvl 5 by T799 at XL1 (16 HP), died T945 to a giant bat (prayed once for +12 HP). Deepest 5. Diving at XL1 is fragile.

## Life 12 (seed 112)
- Dlvl 7 by T888 (took Mines once, came back up OK via overview check). Died T916 to a housecat at HP 2/24. Deepest 7.
- Added Elbereth engraving + rest when HP<40% with a foe adjacent (untested).

## Life 13 (seed 113)
- Dlvl 7 by T730 (XL6, 59 HP), then ~1400 turns stuck on Dlvl 7: corridor blocked by a floating eye (never melee) and a peaceful dwarf; no throwables left
  (I tried `t` + 'b': "You don't have that object"; wasted 2 runs). Died T2126 to a poisoned orcish arrow. Deepest 7.
- INTERFACE: `game.text()` at the `i` inventory printed nothing in my script, so I could not see my inventory letters (cost 1 run).

## Life 14 (seed 114)
- Fast: Dlvl 9 by T505 (XL3, 39 HP). Died T632 to a rothe. Elbereth engraving worked on a fox/straw golem ("turns to flee") but the rothe killed me mid-engrave sequence. Deepest 9.

## Life 15 (seed 115)
- Dlvl 4 only; stuck/slow ~800 turns on Dlvl 4, ate a food ration found on the floor (hunger logic worked). Died T997 to giant bat + jackal while engraving Elbereth at low HP (bats ignore/flutter). Deepest 4.

## Life 16 (seed 116)
- Dlvl 7 by T810 (XL3, 29 HP), died T868 to a wererat while engraving. Deepest 7.

## Life 17 (seed 117)
- Slow: Dlvl 5 (Mines) at T1493 then back up; ~700 turns more on Dlvl 4 re-finding the main '>' (my badstairs memory is per-process, had to hardcode it after the 700-step cap).
  Died T3032 on Dlvl 6 fainting from hunger vs a housecat (ate dog/rat corpses, prayer at alignment 0 did not fix hunger). Deepest 6 (Mines Dlvl 5 earlier).

## Life 18 (seed 118)
- Dlvl 8 by T1241 (XL3, 34 HP); Mines detour on Dlvl 4 cost ~400 turns. Died T1261 to a dog while engraving Elbereth. Deepest 8.

## Summary of sinks
- SELF: stuck-level search loops (hidden exits) 500-1600 turns on several lives; blind spots in my monster detection (':' , shopkeeper '@', floating eye).
- GAME: no starting food (Hungry ~T1100, Weak ~T1750), prayer at alignment 0 unreliable; Mines branch (hostile gnomes) looks like a normal '>'.
- INTERFACE: right after endlife, `nhsdk start` sometimes answered "no running session" and needed a repeat (1 run lost twice); after death my script's next press raises InvalidAction range.
