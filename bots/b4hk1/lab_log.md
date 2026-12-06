# b4hk1 lab log

Playtest batch 4, raw tier. Character: human lawful female Valkyrie.

## Life 1: seed 101

- Setup: `nhsdk start b4hk1 --seed 101`. Character creation with a
  menu-driven script (`create.py`): 3 runs. Time sinks:
  - INTERFACE (1 run): first menu patterns `^valkyrie` did not match, because
    menu rows read "a Valkyrie". Fixed with `\bvalkyrie\b`. Cost: 1 run.
  - Type check failure on a variable reused for a Result and a MenuRow (SELF,
    1 run).
- Start: T:1, Dlvl 1, HP 16, pet little dog.
- Plan: `dive.py` explores with a BFS to the nearest frontier cell (known
  walkable cell next to blank), travels there, fights adjacent letters with a
  plain move (peacefuls prompt and are declined), eats when Hungry, prays when
  HP is low (over turn 100, one prayer per 1000 turns, stored in state.json),
  and descends when `>` is seen and XL >= depth. TARGET_DEPTH = 3 for now.

- Runs 4-6: dive.py first explored Dlvl 1. Two frontier bugs (SELF): marking
  the hero's whole neighbourhood as done hid every corridor, so it said "no
  frontier" after 172 turns; then corridor cells (always next to rock, which
  is blank) made it walk one square at a time. Fixed: done = squares the hero
  stood on or travelled to; prefer frontier cells 6+ steps away. Cost: 3 runs,
  about 800 turns on Dlvl 1.
- GAME: a Valkyrie starts with no food. "You don't have anything to eat." at
  T:1540, status Hungry. Hunger from the start (no ration in the pack) comes
  sooner than I planned for. Prayer is the fix: at turn 1540 the prayer timeout
  is long gone, so praying while Hungry (minor trouble) should work. Not yet
  tested.

- Run 7 (T:1543): the prayer at Hungry did fire (last_pray 1543) but the
  Hungry status was still there afterwards and the loop called `eat` with
  nothing to eat. "You don't have anything to eat." takes no time, so 350
  iterations passed at T:1543. SELF: the loop had no exit for a refused action.
  Cost: 1 run.
- Run 8 (T:2049): dive.py ran on. Fainted from lack of food, a grid bug
  killed the hero. "You die..." and the death questions came through
  `episode closed`.

## Life 1 ended: seed 101, Valkyrie, Dlvl 1, XL 3, T 2049, killed by a grid bug while Fainted (hunger involved)

Time sinks:
- GAME (largest): a Valkyrie starts with no food. Hungry showed at about
  T 1540, Fainting at about T 2000. Prayer at Hungry (minor trouble) did not
  feed the hero. Its alignment record was low (kills only), so the god's fix
  is a coin flip (`prayer.md`). Nothing in the script went for corpses.
- SELF: stayed on Dlvl 1 for 2000 turns. The frontier search treated open
  doors (brown `|` and `-`) as walls, so the stairs were never reached. The
  open-door colour check is in the new dive.py.
- INTERFACE: death questions answered with cancel ("declined"), then
  `episode closed` with no tombstone text in the run output. Only the
  `nhsdk state` line showed "You die...".

## Life 2: seed 102

- Created with create.py (run 9). Changes before the run: open doors count as
  walkable when their colour is brown; hunger: pray only at Weak; food: walk to
  a `%` within 12 squares, `here()` to check the floor text against a safe
  list, then `e` and `y` at "eat it?". MAX_ITER 80 per run to keep runs short.
- Runs 10-14 (seed 102): exploring Dlvl 1 took about 2600 turns and 5 runs
  with no `>` found yet (INTERFACE/SELF: the explorer visits every corner of a
  large level before the stairs; no travel to unexplored areas beyond doors).
  Prayer at Weak worked twice ("pleased", "well-pleased"; T 841 and 1879).
  Corpse eating worked on a lichen ("This lichen corpse tastes okay").
- Found SELF bug: fight() attacked F (brown and red mold) which hurt the
  hero when hit; passive molds. Excluded F from melee. Newts are ':' and
  need to be in the monster set.
- Runs 15-17: the F exclusion and the prayer change worked. Prayer at
  Fainting (T 3023) was "well-pleased" with the gap cut from 1000 to 500 turns.
  "You feel sick" after eating a gecko corpse (probably old: a rotten corpse);
  the script eats any corpse it finds on the square. Still on Dlvl 1 at T 3912
  after 16 runs. The `>` is not known yet: the west side is still unexplored.
- Runs 18-24 (seed 102, Dlvl 1 still): the explorer marked only the squares
  it targeted, so corridor squares next to rock were revisited and searched
  over and over. Found: (a) the stairs can hide under an object, so
  `find(">")` misses them; `travel_to(">")` is the check; (b) monsters in
  doorways (F molds) block BFS. Each fix cost a run. Turn count reached 11000
  on Dlvl 1. SELF.
- Run 24 (T 10516): PRAYER TOO SOON. The second prayer came 1666 turns after the
  first ("well-pleased", T 8850). Tyr: "Thou art arrogant, mortal. Thou must
  relearn thy lessons!", "You feel foolish!", XL 6 to 5 (lost a level). Then a
  third prayer at Fainting drew "Thou hast angered me" and a curse. GAME:
  the prayer timeout after a success is rnz(350), which can exceed 1500, so a
  1000 or 1666-turn gap is not safe. SELF: the gap was too short and the
  script did not stop praying after a bad message.

## Life 2 ended: seed 102, Valkyrie, Dlvl 1, XL 6, T ~11250, food poisoning ("You die from your illness")

- hunger involved (Fainting). Ate an orc corpse that was too old: "Ulch -
  that meat was tainted!", "It must have died too long ago to be safe to
  eat." The script ate any corpse on the square when Fainting. GAME + SELF.
- Dlvl 1 never left: the stairs were not found in 11000 turns. Explorer time
  sink (about 12 runs and 10000 turns). SELF and INTERFACE (`find(">")` misses
  stairs under objects).
- Prayers: T 841, 1879, 3023, 4082, 4927(?), 6198, 7236, 8850 (well-pleased or
  pleased each time) then T 10516 too soon -> angered. Prayer every
  ~1000-1300 turns was barely enough and the last one was not.

## Life 3: seed 103 (plan)

- Corpses only when this run killed the monster on that square within 40 turns.
  Prayer gap 1200 turns and stop praying after a bad reply.

## Life 3 ended: seed 103, Valkyrie, Dlvl 4, XL 3, T 3633, starved into Fainting, killed by a giant bat (hunger involved)

- Dlvl 1 took 1800 turns, Dlvl 2 and 3 about 800 turns each. Runs 26-34.
- Prayers: T 847 (Weak, pleased), T 2464 (Weak, well-pleased). The next
  Weak/Fainting came at about T 3400, only 936 turns after the last prayer.
  The 1200-turn gap kept the script from praying while Fainting, and the
  bat killed the hero. GAME (no food) + SELF (gap too strict when desperate).
- INTERFACE: `travel` does not open doors ("That door is closed."); stepping
  into the door does (autoopen). Added open_adjacent_door (cost 1 run).
- SELF: statue of a grid bug matched "grid bug" in the safe-food list and
  made `e` prompt "What do you want to eat?" several times without time
  passing (cost 1 run, 5 refused prompts).

## Life 4 ended: seed 104, Valkyrie, Dlvl 3, XL 5, T 4443, food poisoning ("You die from your illness") (hunger involved)

- Dlvl 1 and 2 went fast with doors and corridor fixes. Dlvl 3: the
  explorer ran out of frontier squares at about T 3300. The west part of the
  level was behind a hidden door. Fixed: search at corridor dead ends (checked
  by corridor neighbours) and at floor squares next to a wall with rock behind
  it ("wall_spots"). The door was found on the 9th spot (runs 42-43).
- SELF, fatal: the kill record counted "destroy" (zombies). An orc zombie's
  corpse was treated as fresh, and "Ulch - that meat was tainted!" killed the
  hero while it was Weak. Fixed: only "You kill" records a fresh kill.
- INTERFACE: `travel_to(">")` says "Can't find dungeon feature '>'." when the
  level is not explored. That is correct, but it costs a call every loop.

## Life 5 (seed 105) so far

- Dlvl 1 took about 4900 turns: a lot of corridor and door work, plus two
  prayers (T 844 well-pleased, T 2652 well-pleased at Fainting). Dlvl 2 at
  T 5049, XL 4-5, HP 50.
- SELF: `open_adjacent_door` read cell (52, 21), one past the map (y is 0..20),
  and the script crashed with IndexError (runs 53-56, about 3 wasted runs
  plus confusing output because the crash came after the summary-less tail).
  Fixed with bounds check.
- GAME: moving into a peaceful hobbit swapped places with it ("You swap places
  with the peaceful hobbit"), so the fight() peaceful check did not trigger.

## Life 5 ended: seed 105, Valkyrie, Dlvl 3, XL 5, T 7465, killed by a rothe while Fainted (hunger involved)

- Dlvl 1 took about 4900 turns, Dlvl 2 about 1000, Dlvl 3 about 1400 with no
  down stairs found. Prayers at T 844, 2652, 5368, 6274 (all well-pleased).
  Starved to Fainting each time between prayers; the last prayer at T 6274 was
  906 turns after the one before (desperate gap 700).

## Summary of batch run (run 61 was the last)

- Lives: seed 101 (grid bug, Fainted, Dlvl 1, T 2049); seed 102 (food
  poisoning from a tainted orc corpse, Dlvl 1, T ~11250); seed 103 (giant bat,
  Fainted, Dlvl 4, T 3633); seed 104 (food poisoning, Dlvl 3, T 4443); seed 105
  (rothe, Fainted, Dlvl 3, T 7465).
- Biggest lesson: a Valkyrie has no food. Prayer is the only food for ~1000
  turns, and the god only answers if the gap is long enough. Corpses must be
  fresh, and I could not tell fresh from old on screen.
- Filed bug reports: travel does not open doors; obs.find('>') misses stairs
  under objects.
