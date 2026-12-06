# b4op1 lab log

Scripts: `create.py` (character creation), `agent.py` (autonomous explorer:
fight adjacent hostiles with F, eat, pray, step-by-step BFS exploration with
frontier = known walkable cells next to unseen blanks, search dead ends,
descend), `finish.py` (answer death questions), `inv.py`, `food.py`.
State per character in `state.json`, events in `events.log`.

## Life 1: seed 101

- Created with create.py (3 runs: my menu matching matched the menu *header*
  "Valkyrie <race> female <alignment>" and "role forces female" text rows. SELF, 2 runs).
- agent.py v1: frontier marked radius-1-of-hero as "explored", so doorways
  next to dark rooms were never entered and it wandered to search spots
  (SELF, 1 run, ~300 turns). Fixed: frontier = passable cell with a blank
  neighbour that the hero has never been next to.
- Reached XL4 on Dlvl 1, descended to Dlvl 2.
- Hunger: ate the food ration at T739 ("Blecch! Rotten food!" - a food
  ration can be rotten). At T1105 Hungry with nothing to eat; my eat() did not
  notice "You don't have anything to eat." and looped 500 free actions until
  RunawayLoop (SELF, 1 run).
- Prayed at T1109 while only Hungry: "well-pleased" but hunger NOT fixed.
  GAME: with Luck 0 and no altar, pleased() rolls action 1 or 2, which only
  fix *major* troubles (trouble > 0); Hungry is minor (src/pray.c pleased()).
  Pray only at Weak.
- Inventory at T1712 held only the +1 spear: small shield and dagger were
  gone (AC 6 -> 10) and I do not know why; my run log kept only the last 25
  messages (SELF: keep the full message log; now written to msgs.log).
- Fainting at T1712 on Dlvl 2 with 2 food rations visible in a room 50
  squares away. food.py walked to them with travel and ignored the adjacent
  giant bat; fainted, bat bit 10 times.
- END: killed by a giant bat, Dlvl 2, T1753, XL4. Hunger was the cause
  (fainting). Runs used: 10.

## Life 2: seed 102

- agent.py v2 (food targets via farlook of every `%`, pray only at Weak,
  full message log). Picked up lichen corpse and cram ration, ate partly
  eaten food ration. No hunger trouble.
- Descended quickly: Dlvl 3 at XL2 by T580 (levels explored in ~250 turns).
- The `>` on Dlvl 3 was the Gnomish Mines branch. Dlvl 4 (Mines 1) at XL2-3:
  gnomes, a gnome king, a gnome lord with a wand of magic missile. Prayer at
  T1013 healed (first prayer, T>300 rule worked), then HP 27 -> 4 in three
  turns, Elbereth, killed the gnome king, then rested with `s` while the gnome
  lord zapped from out of melee range.
- END: killed by a magic missile zapped by a gnome lord, Mines Dlvl 4, T1025,
  XL3. Hunger not involved. Runs: 2 (13 total).
- SELF (1 life, ~1000 turns): no Mines detection, and depth gate
  (depth < XL+3) far too loose for Mines with a lawful human.

## Life 3: seed 103 (in progress)

- Mines detection via `#overview` (menu rows: section header, then
  "Level N: <- You are here."): after descending, if the section is
  "The Gnomish Mines", go back up and avoid that `>`. Worked at T8863.
- Shop: walked onto `for sale` food repeatedly (food target matched
  "slime mold (for sale...)"); then `o` at a brown `+` spellbook in the
  shop: "You see no door there." x500 -> RunawayLoop (SELF, 2 runs).
  Farlook text includes "(for sale, N zorkmids)", so filtering is easy.
- Stuck ~1500 turns on Dlvl 2: the game's travel `_` routed through a
  pushable boulder (it can, see TEST_TRAV in hack.c) and stopped, my own BFS
  went the long way round, and the two alternated each tick (SELF, 2 runs,
  ~1500 turns). Fixed: walk my own BFS path, travel only when BFS has none.
- Stuck ~4500 turns on Dlvl 3 (SELF, 5 runs):
  * my bounds treated map row y=0 as off-map; a corridor ran along row 0
    (GAME/SELF: NetHack map rows are 0..20, row 0 is used).
  * my BFS treated monsters as walkable, so a step walked into a floating
    eye: "You are frozen by the floating eye's gaze!" (SELF; survived).
  * a diagonal step into a door square failed silently and I marked the
    target unreachable; fixed by learning failed edges (from, to).
  Three prayers fixed Weak hunger during this (T4151, T5172, T6176, T7180,
  T8191 all "well-pleased ... Your stomach feels content").
- Monkey stole the +3 small shield at T9044 (AC 6 -> 10). Probably the
  same in life 1 (GAME: monkeys steal an item, not only nymphs).
- Ate safe fresh corpses whenever not Satiated: much better food economy
  after T8400. "giant beetle" is poisonous (my list was wrong, SELF).
- T9592: Dlvl 7, XL5, HP 45/51.
- Continued: Dlvl 8-9 at XL6 with AC 10. Prayer at T9997 healed. Ate a
  food ration that was "Rotten" three times (rotten ration loops: "Blecch!"
  then "You feel rather light headed").
- Jaguar on Dlvl 9: HP 60 -> 16 in 3 turns. Elbereth made it flee; I rested on
  the square ~50 turns (HP barely regenerates at XL6), the jaguar came back
  (Elbereth in the dust erodes when it scares a monster), my rule "one
  Elbereth per square" made me fight instead of re-engraving. Dead.
- END: killed by a jaguar, Dlvl 9, T10731, XL6. Hunger not the cause (it
  was a big time sink earlier). Runs: 15 (28 total).
- Next: stricter depth gate (AC-aware), re-engrave, wear found armor.

## Life 4: seed 104
- Mines detected and avoided again (T1129). Dlvl 6 at XL5 by T2200.
- A mountain nymph stole dagger (T2325), spear (T2492), shield (T2526),
  food (T2728). Fought bare-handed afterwards. My adjacent-hostile filter
  skipped `I` ("remembered, unseen, creature"), so an invisible hill orc
  hit me ~20 times without reply (SELF).
- END: killed by an invisible hill orc, Dlvl 6, T3338, XL5. Hunger: a
  prayer at T3166 fixed Weak; not the cause. Runs: 3 (31 total).
- Next: attack `I` when "It hits!" is recent; re-check inventory every 300
  turns and after a theft; when unarmed, pick up and wield a weapon.

## Life 5: seed 105
- Item targets oscillated: standing on an item hides its glyph, so my
  "target == hero" test never fired and the bot walked between two armour
  piles 700 times (SELF, 1 run, ~1300 turns). Fixed with a sticky target.
- Then wore splint mail and an orcish helm: AC 6 -> -1.
- Stuck on Dlvl 4 from T2700: the way on was a corridor with a boulder,
  and my BFS treated boulders as walls (SELF). Prayers at T2965 and T3975
  fixed Weak; the one at T4982 (1007 turns later) was too soon: "Thou art
  arrogant, mortal" and lost a level (GAME: the timeout after a prayer is
  rnz(350), which often exceeds 1000).
- Fainting, then two floating eyes in turn blocked the only corridor; the
  game's travel just stood still (no_progress) for 400 turns while I
  fainted. Killed both by throwing the dagger, ate one corpse (telepathy),
  a lichen blocked next; starved before reaching the shop (plan was to sell
  a potion and buy tripe).
- END: died of starvation, Dlvl 4, T6245, XL3. Hunger was the cause.
  Runs: 10 (41 total).
- Next: push boulders (bad edge if the push fails), prayer gap 1300.

## Life 6: seed 106
- Boulder pushing worked (no long stalls). Wore leather armor + orcish helm
  (AC 3). Ate corpses and found rations: no hunger trouble at all.
- Depth gate (depth < XL+3 at AC<=4) let it reach Dlvl 8 at XL5 by T2400.
  A group of Mordor orcs: HP 52 -> 10, prayer used at T1272 (gap rule 1300),
  Elbereth twice, died.
- END: killed by a Mordor orc, Dlvl 8, T2449, XL5. Hunger not involved.
  Runs: 2 (43 total). SELF: depth gate too loose.
- Next: depth < XL+1 (XL+2 at AC<=3); descend only at HP >= 80%.

## Life 7: seed 107
- Found 5 food rations early; no Mines (detected and avoided at T1034).
- A floating eye sealed the hero into a dead-end corridor stub on Dlvl 3
  from ~T1100. My travel-failure rule then marked the real `>` "avoid",
  and the bot searched in place for ~5000 turns, eating all 5 rations
  (SELF, 3 runs, ~5000 turns). My dagger-throw code never fired because
  inventory menu rows carry the item letter in `MenuRow.key`, not in
  `text`; I parsed "b - " from the text (SELF, 1 run). Fixed; throw hit but
  did not kill, then melee: "You are frozen by the floating eye's gaze!"
  ~23 turns, killed it, then fainting + garter snake + werejackal.
- END: killed by a werejackal, Dlvl 3, T6321, XL4. Hunger (Fainting) was
  involved: prayer gap rule kept me from praying 110 turns too early.
  Runs: 6 (49 total).

## Life 8: seed 108
- Dlvl 2 was two rooms; the way on was behind a locked door that my
  kick limit (8) gave up on at T372. The bot then searched for ~2700 turns,
  ate everything, prayed once (T2128), fainted, and jackals killed it while
  it was kicking that door again after I raised the limit to 40.
  (SELF, 3 runs, ~2900 turns.)
- END: killed by a jackal, Dlvl 2, T3266, XL3. Hunger (Fainting) was the
  cause. Runs: 4.
- Next: depth gate D <= XL+1 (XL+2 at AC<=3), pray at Fainting after 800
  turns as a gamble.

## Life 9: seed 109
- Best life so far: kicked doors open, found 2 lembas + rations, AC 0,
  Dlvl 9 by T2992 at XL6 (gate allowed D < XL+3 at AC<=3). Plains centaur
  took HP to ~1/4; I rested with `20s` in the open; a soldier ant arrived and
  killed me in one turn (HP above the 1/7 prayer threshold, so no prayer).
- END: killed by a soldier ant, Dlvl 9, T3075, XL6. Hunger not involved.
  Runs: 2 (56 total).
- Next: engrave Elbereth before resting at HP < 50%; gate D <= XL (XL+1 at
  AC<=3).

## Life 10: seed 110
- Mines avoided again. Prayer used at T1500 (HP low vs cave spiders).
  At T1660 a giant bat (two bites a turn, erratic) took HP 40 -> 0 in 5
  turns; I missed 3 of 5 swings at AC 6; Elbereth at HP 7 then I attacked
  again because the bat bit in the same turn (my rule: any HP loss on
  Elbereth means fight).
- END: killed by a giant bat, Dlvl 4, T1665, XL4. Hunger not involved.
  Runs: 2 (58 total).
- Next: on Elbereth tolerate one hit before fighting.

## Life 11: seed 111
- Best life: AC 2, kept fed (rations, lembas, corpses, lizard), Dlvl 7 at
  XL6 by T2100, Dlvl 8 at T3088. Killed a chickatrice in melee (lucky), then
  a mumak (4d12 butt) killed me from full-ish HP in two turns: no chance to
  pray (HP never sat between 1/7 and 0).
- END: killed by a mumak, Dlvl 8, T3291, XL7. Hunger not involved.
  Runs: 3 (61 total).
- Next: step away from slow big hitters (mumak etc.) instead of meleeing.

## Life 12: seed 112
- Mines avoided. A floating eye sat on the door of an armour shop with me
  inside: three dagger throws (picking the dagger back up between) and three
  melee swings (frozen twice) over ~1500 turns (GAME+SELF).
- Prayed Weak at T3006 (first prayer, fine). Then ate a dwarf corpse lying
  on the shop floor: "You bite that, you pay for it!", the shopkeeper became
  hostile, my bot attacked him (farlook no longer said "peaceful") and he
  zapped a wand of striking.
- END: killed by a wand (shopkeeper Ayancik's wand of striking), Dlvl 4,
  T3037, XL5. Hunger indirectly (eating in a shop). Runs: 2 (63 total).
- Next: check `here` for "for sale" before eating a corpse; never melee
  anything named shopkeeper/priest/watch.

## Life 13: seed 113
- AC 3 with helm + hiking boots, Dlvl 7 at T2955 (XL5), Dlvl 8 by ~T4000.
  Several Elbereth rescues (paper golem, orc mummy, horse fled once).
  Ate a yeti corpse while a black light exploded next to me: hallucinating,
  so farlook names were nonsense ("schroedinbug", "questing beast") -
  my name-based rules (avoid floating eye, safe corpses) are blind then.
- A horse (two attacks, speed 20) found me at HP 14 after Elbereth erosion;
  no prayer (last at T4???, gap rule).
- END: killed by a horse, Dlvl 8, T5731, XL6. Hunger not involved.
  Runs: 3 (66 total).

## Life 14: seed 114
- Dlvl 4 by T1300; two dagger throws at a floating eye. Weak at T2098
  in a fight with a bugbear and a gnome king: prayer fixed hunger, and HP
  went back to 19/48. Elbereth at T2109 and T2324. A hostile housecat
  finished me at HP 12 -> 0 in 3 turns (prayer gap not over).
- END: killed by a housecat, Dlvl 5, T2326, XL5. Hunger was in play (Weak
  during the fight; the prayer it used was then missing). Runs: 2 (68 total).

## Summary of time sinks (tag, cost)

1. SELF, ~5 runs, ~9000 turns: dead-end exploration bugs (row y=0
   treated off-map; diagonal door moves marking targets unreachable;
   travel-vs-BFS oscillation round a boulder; boulders treated as walls).
2. GAME+SELF, ~6 runs, ~8000 turns: floating eyes blocking the only
   corridor/door (lives 5, 7, 12); dagger code broken by the letter parsing.
3. GAME, every life: food. Hunger killed or crippled lives 1, 5, 7, 8 (and 14).
   Hungry is a *minor* trouble a Luck-0 prayer won't fix; 1000 turns is not
   always enough between prayers.
4. SELF, 2 runs, ~1500 turns: item-target oscillation (an item under the
   hero is not drawn).
5. SELF, 2 lives: depth gate too loose (Dlvl 8-9 at XL5-6 with AC 3-10).
