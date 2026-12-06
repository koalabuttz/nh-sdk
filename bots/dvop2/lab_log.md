# dvop2 lab log

Goal: deepest Dlvl per character (seed 100+N, human lawful female Valkyrie,
5000-turn cap per life). Scripts: `create.py` (character creation), `dive.py`
(the diving bot; events go to `events.log`).

## Life 1 - seed 101

- Runs 1-2: create.py. First version matched "Valkyrie" in the race menu
  header and crashed (ChoiceError). Filter `row.selectable` first.
  SELF, 1 run, 0 turns.
- Run 3: dive.py v1 (own Dijkstra over the screen, frontier = walkable,
  unvisited, next to blank; step one key at a time; travel `_` to a known
  `>`). Answered "Step into that vapor cloud?" with n 500 times ->
  RunawayLoop. Now answers y. SELF, 1 run, ~0 turns.
- Runs 4-6: dive works. Dlvl 1->4 by T471 (prayed at HP 4/36 on T421, healed).
  Went down the Gnomish Mines (branch on Dlvl 2) to Dlvl 7 by T1454.
  Ate the food ration at ~T700, Weak at T1550 -> prayed, fixed.
  Spent T1454-2170 on Dlvl 7 (mines) without finding `>`.
  Died T2170: dog chewed HP low, then "KAABLAMM! You triggered a land mine!"
  -> "fell into a pit". Tombstone: "Agent, 0 Au, fell into a pit".
- Mines detection via ^O overview was broken ("You are here" is capitalised),
  so the pick-axe hunting code never ran. SELF.
- Lessons: overview (^O) shows "The Gnomish Mines: levels 3 to 7 /
  Level 7: <- You are here." Mines levels are fast to dive (no doors).
  No low-HP plan besides prayer -> death. Add Elbereth + rest.

## Life 2 - seed 102

- Run 7 create, run 8 dive (2500 actions). Dlvl 4 by T139 (XL1!), then stuck
  on Dlvl 4 for ~1500 turns without finding `>`. Ate the ration (rotten,
  fainted briefly), Weak at T1241 -> prayed (so no prayer left for HP).
  T1632 a giant bat took HP 5/19; engraved Elbereth but died the same turn.
  Tombstone: "Agent, 0 Au, killed by a giant bat".
- Time sinks: stuck level exploration (SELF, 1 run, ~1500 turns); diving to
  Dlvl 4 at XL1 with 19 max HP (SELF plan). I also lost the final map since
  I only tailed output: now the bot dumps the map into events.log every 400
  turns on a level and at the end.
- Changes: search spot scored by unknown area nearby; closed doors opened with
  `o`; eat fresh corpses of kills when Hungry; Elbereth + rest at HP<1/3.

## Life 3 - seed 103

- Run 9 create, run 10 dive (3000 actions). Starved on Dlvl 3 at T3372.
  `>` was on screen on Dlvl 1 from T401 but my Dijkstra could not reach it,
  and the hero idled until T1843. Cause (found in life 4): moving into a
  closed door auto-opens it ("The door opens.") without moving the hero, and
  my step() marked that edge as blocked forever. SELF, ~2 lives, ~3000 turns.
  Also Dlvl 3 1400 turns in a closed-looking area. Prayed at Weak (T1244,
  ok), then at T2259 "You feel that Tyr is displeased." (prayer timeout not
  yet expired, 1015 turns after the last one), at T3266 "Thou art arrogant"
  -> starved. GAME: prayer timeout after a success is rnz(350), can exceed
  1000. Tombstone: "Agent, 0 Au, died of starvation". Hunger: yes.

## Life 4 - seed 104

- Runs 11-16. Found the door bug (log line "step ... blocked: The door opens."),
  then the search bug: search_spot() skipped the hero's own square because it
  reads '@', so the hero walked between two dead ends forever (SELF, 2 runs,
  ~1700 turns on Dlvl 3). Fixed both.
- Search then found a locked closet door after ~60 turns; kicked it open; a
  crowd (acid blob, gnome zombie, coyote, bat) took HP 28 -> 4; Elbereth
  scared all but the bat kept biting. Tombstone: "Agent, 0 Au, killed by a bat",
  Dlvl 3, T2094. Hunger: prayed at Weak T1635, so no prayer for HP.
- Next: rest at HP<40%, escape down stairs if standing on `>` at HP<50%,
  farlook `^` to find trap doors/holes, log farlook of every `>`.

## Life 5 - seed 105

- Runs 17-18. Dlvl 4 by T484 (XL2). Then ~750 turns stuck inside a shop:
  autopickup (on by default) picked up shop goods, so the shopkeeper stood
  in the door and my bot answered "Really attack?" with n forever. GAME/SELF,
  1 run, ~750 turns. Now `@` toggles autopickup off at the start of a life.
- T1235 werejackal + jackals: HP 10/29, Elbereth (jackals still bit, the
  engrave turn), prayed at 5/29 (healed, "pleased"), the werejackal summoned
  more jackals, died 6 turns later. Tombstone: "Agent, 0 Au, killed by a
  werejackal", Dlvl 4, T1242. Hunger: no.
- Farlook of `>` says "(staircase down)" vs (presumably) "(branch staircase
  down)" - used to pick the Gnomish Mines on Dlvl 2-4 (explore up to 450
  turns looking for it). Plan: mines for XP + dwarf pick-axe, then back up to
  the branch level and dig down in the main dungeon.

## Life 6 - seed 106

- Runs 19-20. Autopickup now off. Dlvl 2 T139, Dlvl 3 T660, mines Dlvl 4
  T1124 (XL3), HP 25 -> 10 within 3 turns of arriving; Elbereth; prayed at
  3/36 (T1156, worked). Dlvl 5 T1245, HP 46 -> 14 by T1279, Elbereth,
  rested, died T1355. Tombstone: "Agent, 0 Au, killed by a gnome king".
  Hunger: no. I did not keep the message log, so I could not see what did
  the damage -> now every run appends game.log to messages.log.
- Rule change: on Elbereth, if HP still drops with a hostile adjacent, fight.

## Life 7 - seed 107

- Runs 21-22. Main dungeon only (never saw a branch `>` despite exploring
  450 turns on each of Dlvl 2-4: SELF plan, ~1000 turns). Dlvl 5 T1625,
  Dlvl 7 T1922 (XL4, 42 HP). Prayer spent on Weak hunger at T1610.
  T1942 a werejackal (@ form ignores Elbereth) summoned jackals and a fox:
  42 -> 0 in 3 turns. Tombstone: "Agent, 0 Au, killed by a fox". Hunger:
  yes indirectly (prayer used up).
- Changes: dropped the mines preference; pick up real food within 6 squares
  (here() + `,`) so the prayer stays free for HP; Elbereth/rest also when two
  or more hostiles are adjacent and HP < 60%.

## Life 8 - seed 108

- Runs 23-25. Run 24 crashed: InvalidAction 'kind' pressing `e` while a
  --More-- was open (SELF, 1 run); tick() now catches InvalidAction.
  Picked up a slime mold, a pear. Dlvl 5 T583, Dlvl 6 T1185 (602 turns on 5),
  ended up in the Mines (no branch info when only one `>` seen), Dlvl 7
  T1811 (XL5, 56 HP). Gnome lord with a bow, prayed at 4/56 (T1821, ok).
  Giant spider killed me T1972. Tombstone: "Agent, 0 Au, killed by a giant
  spider". Hunger: Hungry at the end, not causal.
- Pattern over lives 1,7,8: Dlvl 7 around T1800-2000 at XL4-6, then death
  from arriving hurt / a crowd. Change: rest on the `>` until HP >= 70%
  before descending (escape down if attacked), and escape up `<` if hurt on
  the arrival square.

## Life 9 - seed 109

- Runs 26-27. Best so far: Dlvl 5 T750, 6 T770, 7 T840, 8 T928, 9 T1050
  (XL3-4!). Found 2 lembas + tripe on Dlvl 4. On Dlvl 9 a dog and two rabid
  rats took HP to 13/57; rested (search) after a hidden passage; an unseen
  monster zapped a wand of striking 3 times. Tombstone: "Agent, 0 Au,
  killed by a wand", Dlvl 9, T1254. Hunger: no. Prayer was unused (HP never
  sat below 1/7 long enough).

## Life 10 - seed 110

- Runs 28-29. Prayed at 5/20 on Dlvl 4 (T501). Dlvl 8 at T1095 (XL3, 34 HP)
  arriving and immediately HP 4/34 (rabid rat etc.), Elbereth, rested;
  died T1258 to a rabid rat at XL4. Tombstone: "Agent, 0 Au, killed by a
  rabid rat", Dlvl 8. Hunger: no.
- Insight: every life dies with 3000+ turns unused. Turns are not the
  constraint; survival is. Changes: rest on `>` to 90% HP before going
  down; rest at HP<50%; when Dlvl > XL+3 (and T<3500, <800 turns on the
  level) explore the level fully before descending, for XP and food.

## Life 11 - seed 111

- Runs 30-31. Dlvl 5 at T594 still XL1 (16 HP); a giant bat: prayed 5/16
  (T601, ok). The hold-back rule did not trigger because each level was
  already fully explored when the `>` was chosen. Dlvl 6 T896 XL2 21 HP:
  hill orcs (thrown daggers ignore Elbereth) and a rabid rat. Tombstone:
  "Agent, 0 Au, killed by a rabid rat", Dlvl 6, T943. Hunger: no.
- Change: keep the kitten. On the `>`, wait (search 2 at a time, up to 40
  tries) until the pet is adjacent before descending.

## Life 12 - seed 112

- Runs 32-33. Waited for the kitten once (it followed to Dlvl 2), then lost it.
  On Dlvl 3 (XL1) a bat in a shop: my fight code picked the shopkeeper as the
  "hostile" target; moving into a peaceful shopkeeper does not ask "Really
  attack?" here, it says "You do not owe Narodnaja anything. Moreover, you
  have no gold." and takes the turn. The bat bit me every turn while I
  "paid". Prayed at 1/16 (ok), died 6 turns later. Tombstone: "Agent, 0 Au,
  killed by a bat", Dlvl 3, T278. GAME+SELF, 1 life.
- Fix: an attack whose messages have no hit/miss/kill marks that square
  peaceful for 30 ticks; '@' targets are tried last.

## Life 13 - seed 113

- Runs 34-35. XL4 by T174 (the kitten fight + luck). Giant ant on Dlvl 4,
  then on Dlvl 5 I was polymorphed (status "hp 9/10 xl None": "You bite the
  giant ant") - probably a polymorph trap. Prayed at 4/10 (T592, ok). Stuck to
  a violet fungus ("You cannot escape from the violet fungus!") while the
  giant ant bit; my new "did not fight" rule wrongly marked the ant as
  peaceful. Tombstone: "Agent, 0 Au, killed by a giant ant", Dlvl 5, T653.
  Hunger: no. SELF.
- Fix: peaceful only on explicit texts ("You do not owe", "Moreover", ...);
  never melee F (molds) unless stuck; F and e cost 200 in pathing.

## Life 14 - seed 114

- Runs 36-37. Lost the kitten on Dlvl 1 (descended at T13). Dlvl 5 T366
  (XL2): gnome queen + gnomish wizard, Elbereth, prayed 2/42 (T398, ok).
  Dlvl 7 T603. Food ration interrupted ("You stop eating"), then gone
  (a mountain nymph was around: probably stolen). Fainted from hunger at
  T1236 with a wolf, hill orc and orc zombie around; no prayer left.
  Tombstone: "Agent, 0 Au, killed by a wolf", Dlvl 7, T1243. Hunger: YES.

## Life 15 - seed 115

- Runs 38-39. Slow: Dlvl 5 at T837 still XL1 (688 turns on Dlvl 4); held
  back on Dlvl 5. Dlvl 6 T1220. Zombies (elf, dwarf, orc). Prayed 4/33 at
  T1583. Then my corpse-eating code ate the corpse of a dwarf ZOMBIE I had
  just destroyed (the prompt says "dwarf corpse", my blacklist looked for
  "zombie" in the prompt): "You feel deathly sick." Tombstone: "Agent, 0 Au,
  poisoned by a rotted dwarf corpse", Dlvl 6, T1606. Hunger: yes (that is
  why it ate). GAME+SELF.
- Fix: never eat after a kill message naming a zombie or mummy.

## Life 16 - seed 116

- Runs 40-41. Entered the Mines. Dwarves here are peaceful to a lawful
  Valkyrie ("You swap places with the peaceful dwarf"), so no pick-axe from
  them. Prayed 4/36 at T746. Dlvl 7 at T898; a level teleporter on Dlvl 7
  sent me to Dlvl 2 at T1037 (walked back to 6 by T1364). Died on Dlvl 6
  (mines) T1623 to an iguana at HP 12/49 after Elbereth. Tombstone: "Agent,
  0 Au, killed by an iguana". Max Dlvl 7. Hunger: Hungry, ate a gnome corpse.
- GAME: an uncontrolled level teleporter picks 1..depth+3 (not the current
  one): from depth d the chance to go deeper is 3/(d+2), and only the deepest
  level counts, so stepping on one is worth it. The bot now walks onto known
  level teleporters from Dlvl 4 on (like trap doors and holes).

## Life 17 - seed 117

- Runs 42-43. Kept the kitten this time (it became a large cat). Stuck on
  Dlvl 2 from T223 to T3758 (3535 turns!) searching for a hidden passage;
  the west half of the map was never found. Fainted at T3644, prayed (ok).
  Then Dlvl 3 -> 8 in 450 turns (T4212). Wererat + rats at Dlvl 8, Elbereth,
  died T4402. Tombstone: "Agent, 0 Au, killed by a wererat". Hunger: yes
  (fainting on Dlvl 2, fixed by prayer).
- Search spot candidates skipped squares showing an object ('$', '%') even
  in corridors; now any remembered floor/corridor counts, per-spot cap 20.
  SELF, ~3500 turns.

## Life 18 - seed 118

- Runs 44-45. Mines again; killed a (hostile) dwarf on Dlvl 6 at T~1450:
  "a dwarvish mattock" in the pile, picked up (letter g). The bot climbed back
  to the branch level (Dlvl 3, T1490) and dug down: Dlvl 4 T1526, 5 T1556,
  6 T1583, 7 T1609 - about 25-30 turns per level, including interruptions.
  Landed next to a fire ant while wielding the mattock (unskilled: missed
  4 times), HP 48 -> 14 in 2 turns, died T1748. Tombstone: "Agent, 0 Au,
  killed by a fire ant", Dlvl 7. Hunger: no.
- This is the way down. Changes: re-wield the long sword (`w a`) before any
  fight; prefer the Mines branch again (300 turns budget on Dlvl 2-4); chase
  red/blue `h` and attack dwarves with `F` even when peaceful (source,
  src/mon.c xkilled: a peaceful kill is alignment -5 and 50% Luck -1).

## Life 19 - seed 119

- Runs 46-47. Prayed 5/16 on Dlvl 3 (T606). Fell through a trap door
  (farlook said "trap door"; the bot walked onto it on purpose) to mines
  Dlvl 5 at T1011. Then started eating while a gnome with an aklys was next
  to me (my hunger check ran before the fight check), was interrupted twice,
  died T1044. Tombstone: "Agent, 0 Au, killed by a gnome", Dlvl 5. Hunger:
  yes (eating mid-fight). SELF. Fix: eat only with no hostile adjacent.

## Life 20 - seed 120

- Runs 48-49. Never found the `>` on Dlvl 1 in 3249 turns (5 rooms, many
  search spots, 188 search bursts of 10). Prayed twice (Weak at T1267, and
  2/38 + Fainting at T2271, both fine). Died to a jackal at T3249.
  Tombstone: "Agent, 0 Au, killed by a jackal", Dlvl 1. Hunger: yes.
  The map showed an east-wall '-' (door?) at the right room that the bot
  never went through; I cannot tell why from the dump. Added a frontier/door
  dump (with reachability and bad-target counts) to the stuck map. SELF.

## Life 21 - seed 121

- Runs 50-51. Best: Dlvl 10. F-attacked a dwarf on mines Dlvl 4 (T1059),
  it dropped a pick-axe. Climbed to Dlvl 3, dug: 4 T1107, 5 T1144, 6 T1170,
  7 T1201, 8 T1302, 9 T1426, 10 T1452. Arrived hurt each time; homunculus
  sleep bite, then a giant spider + vampire bat on Dlvl 10. Prayed 5/40
  (T1457), died T1462. Tombstone: "Agent, 0 Au, killed by a vampire bat".
  Hunger: no. (5.0 Valkyries start with "a +1 spear"? the `a` slot said so.)
- Change: with a pick, rest on Elbereth to 80% HP before each dig.

## Life 22 - seed 122

- Runs 52-55. Got a pick-axe again and dug from Dlvl ~4 to 9 (Dlvl 9 at
  T1527). A werejackal bit me: lycanthropy. Prayed 6/47 (T1558, ok, but that
  prayer went to HP, not the lycanthropy). At T1599 I turned into a jackal
  ("Agent the Werejackal", HD:2, HP 6(6)): "You aren't able to use or apply
  tools in your current form", and "You can't open anything -- you have no
  hands!" made my step() retry a door 500 times -> RunawayLoop twice
  (SELF, 2 runs, 0 turns). Fixed: "no hands"/"You can't" block the edge;
  while polymorphed and holding a pick, wait (search 20).
- Back in human form, a panther killed me T1876. Tombstone: "Agent, 0 Au,
  killed by a panther", Dlvl 9. Hunger: no.

## Life 23 - seed 123

- Runs 56-57. Found 2 candy bars + a food ration on Dlvl 2. Prayed 4/37
  on mines Dlvl 4 (T511). F-killed two dwarves (one peaceful: "The dwarf
  gets angry!"), neither dropped a pick. Mines Dlvl 6 at T612: gnome lords,
  engraved Elbereth at 17/45 (wasted the turn: it kept hitting), then fought
  on the square (which erases Elbereth anyway). Tombstone: "Agent, 0 Au,
  killed by a gnome lord", Dlvl 6, T623. Hunger: no.
- Change: with one adjacent hostile and HP >= 25%, fight instead of
  engraving.

## Life 24 - seed 124

- Runs 58-59. Two jackals at Dlvl 2, XL1, many misses. Prayed at 3/16
  (T273): "You feel that Tyr is satisfied." (alignment record still 0, the
  50% roll failed, no heal - as learnings/prayer.md says). Tombstone:
  "Agent, 0 Au, killed by a jackal", Dlvl 2, T277. Hunger: no. GAME.

## Life 25 - seed 125

- Runs 60-61. Mines from Dlvl 3. F-killed two peaceful dwarves (no pick
  in either pile; with the spear I missed 5 of 7 swings). Went down to Dlvl 6
  at 13/38 HP; a dwarf with a mattock killed me T637. Tombstone: "Agent, 0
  Au, killed by a dwarf", Dlvl 6. Hunger: no.
- Change: only hunt dwarves at HP >= 60% (chase at >= 80%).

## Life 26 - seed 126

- Runs 62-63. Slow at XL2 (Dlvl 3 T376, Dlvl 4 T706, mines). An invisible
  gnome lord: 23 -> 6 HP, engraved, died the same turn (6 HP is above the
  prayer threshold of <=5 or <1/7). Tombstone: "Agent, 0 Au, killed by an
  invisible gnome lord", Dlvl 4, T727. Hunger: no.

## Life 27 - seed 127

- Runs 64-65. Prayed 5/16 at T588. Dlvl 4 (mines) at T742, XL1. F-attacked
  a dwarf; the kitten killed it: pick-axe (T1192). "Call a puce potion:"
  line prompt surprised travel (InvalidAction, recovered). Climbed to Dlvl 3,
  dug to 4 (T1305) and 5 (T1331); a rothe (3 attacks/turn) took 31 -> 5;
  Elbereth, rested, rothe came back. Tombstone: "Agent, 0 Au, killed by a
  rothe", Dlvl 5, T1448. Hunger: no.

## Life 28 - seed 128

- Runs 66-67. Dlvl 4 at T706 (XL2). Prayed 4/25 at T1116. A blue `e`
  (floating eye) sat in the only corridor west; my pathing gave it cost 200
  but still routed through it, so after ~1000 turns of searching the hero
  walked into it, was paralysed, and a gecko bit ~40 times. Tombstone:
  "Agent, 0 Au, killed by a gecko", Dlvl 4, T2302. Hunger: no. SELF.
- Fix: `e` and `F` cells are impassable in pathing (not just expensive).

## Life 29 - seed 129

- Runs 68-69. 1194 turns on Dlvl 3 searching (found the way at T1783).
  Prayed at Weak T1623. Dlvl 6 T2191, killed a dwarf (no pick), Dlvl 7
  T2608 at XL3 (32 HP); held back to explore; a rothe killed me T2813.
  Tombstone: "Agent, 0 Au, killed by a rothe", Dlvl 7. Hunger: prayed at Weak.

## Life 30 - seed 130

- Runs 70-71. Slow early (Dlvl 3 at T932, 616 turns on Dlvl 2 with a `>` my
  travel could not reach: "no_progress" 4 times, then found another way).
  Steady after: Dlvl 5 T1625, 6 T1962, 7 T2169, 8 T2458 (XL4, 34 HP).
  Food was fine (picked up rations/slime mold). Gray ooze + a gnomish wizard
  with a wand of fire. Tombstone: "Agent, 0 Au, killed by a bolt of fire
  zapped by a gnomish wizard", Dlvl 8, T2481. Hunger: no.

## Notes

- GAME (source, src/hack.c test_move): moving into a closed door with
  autoopen opens it and takes NO time (`context.move = hero moved`). The SDK's
  took_time=False / turns=0 for "The door opens." is right. My step() treated
  that as "blocked" and lost two lives to it.
- Stopped after 71 `nhsdk run` calls. Deepest: Dlvl 10 (seed 121).

## Time sinks (rough)

1. SELF: exploration bugs (door-open marked blocked; search spot skipped the
   hero's own square; object squares excluded from search spots): lives 3,4,
   17, 20 - ~8 runs, ~10,000 turns on Dlvl 1-3.
2. SELF/plan: diving at XL1-4 and dying on Dlvl 5-9 with 3000+ turns unused
   (every life) - survival, not turns, was the constraint.
3. GAME: prayer timeout (displeased at 1015 turns after a prayer; "satisfied"
   with alignment 0 = no heal), werecreature summons, nymph theft of food.
4. SELF: corpse/food bugs - ate a zombie's corpse (life 15), ate mid-fight
   (life 19), food-prayer collisions (lives 2,3,7,14): ~4 lives.
5. SELF: polymorph loop (RunawayLoop x2, 2 runs) and shopkeeper "pay" loop
   (life 12), floating eye pathing (life 28).
