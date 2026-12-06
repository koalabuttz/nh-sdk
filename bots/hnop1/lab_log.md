# hnop1 lab log

Autopilot `play.py` (fight adjacent hostiles with F+dir after farlook, eat
safe fresh corpses of own kills, eat rations when Hungry, pray when HP<1/7 or
Weak, explore by BFS frontier + `_` travel, search when no frontier, descend
when `>` known). State in `state.json` keyed by `game.character`.
`create.py` makes the Valkyrie (gender menu is skipped: Valkyries are female).

## Life 1 - seed 101

- Start: +1 spear (not long sword in 5.0!), +0 dagger, +3 small shield,
  1 food ration, little dog.
- Hungry at T~730 (ate ration), Hungry again T~1770, Weak T1867 -> prayed,
  "well-pleased", hunger fixed.
- Died T2366 on Dlvl 3 in the Gnomish Mines, "killed by a gnome", XL3
  29 max HP: a group of gnomes / gnome lords with bows and crossbows.
  No prayer because my timer demanded 1000 turns since the last prayer (499).
- Time sinks:
  - SELF (3 runs, ~800 turns): standing on `>` hides it from `obs.find(">")`;
    the bot never "saw" the stairs it stood on and searched in place for
    hundreds of turns. Fix: probe with `travel_to(game, ">")` (finds the
    feature under the hero, returns `arrived`) and remember the position.
  - SELF (2 runs, ~400 turns): a gas spore next to the hero (never-melee)
    made the fight step return without doing anything, forever; and
    travel does not move while a hostile is adjacent. Fix: fall through,
    manual `m`+dir step along own BFS path.
  - GAME (1 run): "Step into that vapor cloud?" after killing a fog cloud;
    cancelling it made travel fail repeatedly. Answer y.
  - SELF (death): prayer threshold too conservative, no Elbereth when
    swarmed, walked into the Mines at XL3.

## Life 2 - seed 102

- Added: Mines detection by `#overview` after each descent (go back up if
  the "You are here" line is under "The Gnomish Mines"), Elbereth when
  HP < 40% with a hostile adjacent, prayer gaps 450 (HP) / 700 (hunger),
  stepwise exploration walking (records every square stood on, so corridor
  rock is not mistaken for frontier).
- Reached Dlvl 4 by T70?? no: Dlvl 3 by T70 at XL1 (rule "depth<=2 always
  descend"), Dlvl 4 at ~T600 via the "500 turns on level" fallback while
  looping on a target. XL2 on Dlvl 4: too deep.
- Prayed T660 for HP (pleased, fixed). Prayed T2410 for Weak hunger.
- Died T2528 Dlvl 4, "killed by a giant ant", XL4, 40 max HP: engraved
  Elbereth at T2458 and then rested on it with `ms` while the ant kept
  biting (HP 17 -> 2 over 8 turns). Prayer was used up on hunger 118 turns
  before.
- Time sinks:
  - SELF (1 run, ~350 turns): travel/manual-step oscillation toward one
    target (126 "manual step j"), the level timer then sent the bot down
    under-levelled. Fix: give up on a target after 6-8 tries.
  - SELF (1 run, ~300 turns): marking cells along my BFS path as "seen"
    after `_` travel (travel took a different route) hid real frontier;
    exploration stalled into searching. Fix: walk step by step.
  - GAME: "Really step onto that sleeping gas trap?" -- my paths went over
    known traps; cancelling wasted many steps. Avoid `^` in BFS.
  - GAME/SELF (death): resting on Elbereth while still being hit. A scared
    monster that cannot flee can still attack; must fight back when HP keeps
    falling.
  - GAME: hunger. No food besides the one ration; prayer used for hunger
    leaves no prayer for HP.

## Life 3 - seed 103

- Added: explicit `o`+dir door opening (kick when "locked"), trap squares
  excluded from BFS, food pickup when walking over food, Elbereth fallback
  to fighting when HP keeps dropping.
- Dlvl 1 took 1300 turns (T1-1321): closed doors were never opened because
  stepping into a `+` did not open it (no autoopen?) and the target was
  then marked failed. SELF/GAME, 2 runs (+1 debug run), ~1100 turns.
- Mines detection worked at T2576 (D4 -> mines D5 -> back up).
- Then 1300+ turns on Dlvl 4 without finding the main `>`: 106 search spots
  x 15 turns. SELF (2 runs, ~1300 turns). Hunger handled by prayer every
  ~1000 turns (T2544, T4537), well-pleased each time.
- Elbereth worked well against a rothe and gecko ("turns to flee").
- Ended at the cap: T5005 (overshot by 5 -- check the cap per step), alive,
  Dlvl 4, XL5.

## Life 4 - seed 104

- Policy now: descend when XL+1 >= depth; enter the Mines only at XL>=5 or
  when the level is searched out (25 spots) and the Mines `>` is the only
  one known.
- Fast start: Dlvl 5 by T689 (XL3). Then stuck ~2200 turns on Dlvl 5 in two
  small rooms: SELF (3 runs incl. 1 debug, ~2000 turns):
  - an object lying on a doorway hides the door symbol, so my BFS planned a
    diagonal step out of a doorway, which the game refuses; the target was
    marked failed. Fix: remember door squares; a refused diagonal step marks
    both squares as doorway.
  - search spots excluded doorways and squares with objects; the hidden
    corridor was beyond a doorway. Fix: search on doorways with blank
    outside, bonus score.
  - when nothing was left, the bot searched in place forever. Fix: reset the
    searched list.
- Died T2975 Dlvl 5, "killed by a werejackal" (XL4, 40 max HP). It was in
  `@` form: `@` ignores Elbereth; I engraved twice instead of fighting. The
  last prayer (hunger, T2592) was 383 turns earlier, my HP gap was 450.
  GAME (Elbereth does not scare @ humans/minotaurs) + SELF (prayer gaps).

## Life 5 - seed 105

- Added: armor pickup+wear for safe-appearance items, boulders passable
  (pushed) unless a push fails, trap-door use when stuck, stall detector
  (stop the run after 250 turns with no new map, kills or level change).
- Dlvl 4 by T693 (XL2). Then never found the main `>` on Dlvl 4: T693-T4984.
  ~4300 turns, 5 runs. SELF:
  - an acid blob in a corridor was in NEVER_MELEE and my BFS treats monster
    squares as walls: the reachable area shrank to nothing and the bot
    searched in place for 1300 turns (1 run). Fix: melee acid blobs; stall
    detector.
  - search spots were reached with `_` travel; a failed travel marked the
    spot "searched" without searching. The dead-end corridors next to the
    unexplored half of the map were never searched. Fix: walk my own BFS
    path to search spots, 25 searches at dead ends.
  - prayers for Weak hunger at T2386, T3234, T4087: food is the binding
    constraint without a steady corpse supply.
- Walked into a general store while searching and picked up an unpaid egg
  at T4983 (GAME). Fix: never pick up "for sale" items.
- Ended at the cap T4984, alive, Dlvl 4, XL5.

## Life 6 - seed 106

- Dlvl 3 by T372 (XL2). Then ~3000 turns lost on Dlvl 3: the level had two
  `>` (one the Mines branch). Standing on one hides it, `obs.find(">")` then
  returned only the other one, which the bot could not reach (gas spore,
  doorway with object), so it oscillated "to_stairs" 500+ times. SELF
  (4 runs, ~3000 turns). I first wrongly suspected `travel_to` reporting
  `arrived` falsely; it was right (the hero was on the other `>`). Fix:
  remember every `>` ever seen; if the hero stands on one, press `>`;
  otherwise go to the nearest; verify an `arrived` probe with `here()`.
- Fainted from hunger at T3937 (prayer gap 700 not met; prayed at T3385
  for HP). Fix: pray when Fainting after 300 turns.
- HP max 10 and AC10 at T3385: probably polymorphed (shield fell off).
  GAME, not diagnosed.
- Died T4653 on Dlvl 6 (arrived T4625), XL4, AC10: "killed by a dingo"
  while engraving Elbereth amid a dingo, kobold and giant bat.

## Life 7 - seed 107

- First two runs wasted (SELF, 2 runs, ~150 turns but 8000 idle actions):
  my own edit had put `return "to_stairs"` in the branch where the hero
  already stands on `>`, so the bot never pressed `>`. Found by reading
  state.json (an "up" list thousands long).
- After the fix: Dlvl 6 by ~T2700, XL5, wore an orcish helm (AC5), ate 2
  food rations found on the floor plus many corpses. Prayers at T2330
  (HP 1/35, giant ant) and T3293 (HP 7/52, Uruk-hai) both worked.
- Died T3447 Dlvl 6, "killed by an Uruk-hai", XL5 52 max HP. Went back to
  exploring at 25/52 HP, met an Uruk-hai pack plus a giant bat; Elbereth
  kept being "not holding" (bat bites), the bot attacked, which erases the
  engraving. SELF: resting threshold too low (50%).

## Life 8 - seed 108

- Picked up and wore armor: AC0 by T2783 (helmet, boots, cloak or body
  armor from the floor).
- Stuck ~1000 turns on Dlvl 5: two floating eyes in a doorway and corridor,
  the bot kept trying to reach the `>` behind them (to_stairs x1069).
  SELF (1 run, ~1000 turns). Fix: throw a spare dagger at an adjacent
  floating eye, pick daggers back up, back off from unreachable stairs for
  150 turns.
- Dlvl 7 at T4242 (XL6, 66 HP). Prayed for Weak hunger T4510.
- Dlvl 7 had a door leading to nothing (hidden corridor); searching did not
  find it in ~700 turns.
- Ended at the cap T4982, alive, Dlvl 7, XL6. Best life so far.

## Life 9 - seed 109

- One run. Dlvl 4 T1105, Dlvl 5 T1424, Dlvl 6 T2394 (XL4, by the
  "800 turns on the level and XL+1 >= depth" rule). Prayed for Weak T2746.
- Died T3549 Dlvl 6, "killed by a giant bat", XL4 36 max HP. HP 17 -> 7 in
  three turns; 7/36 is not "low HP" for the god (needs HP<6 or HP<1/7 max),
  so the bot did not pray although the timer allowed it. GAME: at 36 max HP
  the prayable window is HP 1-5, one bat turn wide.

## Life 10 - seed 110

- Dlvl 6 by T~2000 (XL5). Bug: "2 orange gems" matched my food regex
  ("orange"): 3136 refused eat attempts in one run (SELF, 1 run, 0 turns).
  Fix: word-bounded food names, NOT_FOOD words, remember inedible letters.
- A gas spore adjacent made the BFS area tiny -> idle searching ~600 turns
  (SELF, 1 run). Fix: melee gas spores when HP > 27 (explosion is 4d6).
- Died T3321 Dlvl 6, "killed by a plains centaur", XL6 62 max HP. Prayer
  at T3308 (HP 6/62) restored full HP, then the centaur (fast, crossbow +
  kicks) took all 62 HP in ~10 turns while the bot engraved Elbereth and
  rested. The bot never closes in on monsters that are not adjacent.
  Fix: engage visible hostiles within 7 squares (farlook-checked).

## Life 11 - seed 111

- Dlvl 5 by ~T1100 at XL4 (descent rule was off by one: it compared the
  current depth, not the target). Picked up and put on an orcish helm in
  the middle of a hill orc fight (wearing takes turns).
- Died T1274 Dlvl 5, "killed by a hill orc", XL4 45 max HP: second prayer
  (HP 4/45) too soon after the first -- no shimmering light, killed while
  praying. SELF: prayer gap 250 too optimistic.
- Fix: descend only when XL >= current depth (so XL5 for Dlvl 6), emergency
  prayer needs 500 turns unless Elbereth is impossible (then 250), no
  pickups with a monster within 3 squares.

## Life 12 - seed 112

- Dlvl 4 by ~T1000, XL5 at T2400 (the stricter descent rule held it on
  Dlvl 4). Prayer at T2426 (HP 5/40) worked.
- Died T2448 Dlvl 4, "killed by a wand": the bot meleed a gas spore next
  to a shop; the explosion angered the shopkeeper Nallihan (farlook then
  showed "(Nallihan)" without "peaceful"), who killed the hero with a wand
  of striking. GAME (1 life). Fix: no gas spore melee with an `@` within 3.

## Life 13 - seed 113

- One run to the cap. D2 T38, D3 T345, D4 T1266, D5 T2260, D6 T3543,
  D7 T4386 (XL6, 65 HP). Stall recovery fired three times (searched-out
  levels). Prayers: T1437, T2749, T3615 for Weak hunger, T4909 for HP 9/65
  (dwarf mummy) -- all "well-pleased". Fainting again at the end.
- Ended at the cap T4982, alive, Dlvl 7. Hunger: 3 of 4 prayers went to
  food; corpses of own kills were not enough.

## Life 14 - seed 114

- Dlvl 4 by ~T1000. Then a ping-pong bug of my own: the "level searched
  out -> take the Mines stairs" rule (XL>=3) and the "this is the Mines,
  go back up" rule (XL<5) disagreed; the bot went down and up 35 times
  between T2035 and T2204, hit by gnomes on every arrival. SELF (1 run,
  ~200 turns, and the life). Fix: a level whose Mines stairs were
  deliberately unblocked is marked `mines_ok`, and the go-back-up check
  is skipped.
- Died T2226 Dlvl 4, "killed by a rothe", XL4 40 max HP, while engraving
  Elbereth at low HP right after the ping-pong.

## Life 15 - seed 115

- D2 T21, D3 T691, D4 T1626 was the Mines (XL<5, back up), main D4 T1688.
  Then ~3300 turns on Dlvl 4 without finding its `>` (stall recovery fired
  four times; the only Mines stairs were on Dlvl 3, so nothing to unblock).
  SELF/GAME: hidden-passage search is still the weakest part.
- Prayed T4248 for Weak hunger. Ended at the cap T4980, alive, Dlvl 4,
  XL5, HP 18/48 (fighting a giant ant at the end).

## Summary (64 `nhsdk run` calls, 15 lives, seeds 101-115)

Biggest time sinks, all tagged:
1. SELF - exploration/search bugs that left the bot searching or walking in
   place (stairs hidden under the hero, BFS walls from monsters, doorways
   with objects, failed travel marking spots searched, my own broken edit):
   ~15 runs, >15,000 game turns across lives 1-8.
2. GAME - hidden corridors: levels whose `>` sits behind a secret passage
   (lives 3, 5, 8, 15) cost 1,000-3,300 turns each.
3. GAME - hunger: one ration, corpses not enough; most prayers went to
   Weak hunger (roughly every 900-1300 turns), leaving none for HP.
4. GAME - low-HP fights: Elbereth does not stop @, ranged attackers or
   erratic bats; the god's "low HP" window (HP<6 or <1/7 max) is narrow.
5. SELF - descent thresholds (off-by-one, Mines ping-pong) put XL2-4
   characters on Dlvl 4-6.
