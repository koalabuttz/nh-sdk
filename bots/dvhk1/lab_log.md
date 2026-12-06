# dvhk1 lab log

Notes from each session: what you tried, what happened, what to try next.
Record what burned time, so the SDK and the knowledge base can improve.

## Session 1

- Goal:
- Observations:
- Next:

## Life 1: seed 101 (dead, Dlvl 1, T3017, killed by a newt, Fainted)

- Created the Valkyrie with create.py (2 runs: first run picked "Valkyrie" in the
  race menu's header text; fixed by matching selectable rows only).
- Dive v1 (run 5-7): frontier = nearest walkable square next to a blank square. Solid
  rock is blank too, so every corridor square was a "frontier" forever. INTERFACE/SELF.
- Dive v2 (run 8-11): HP and hunger guards added. Hungry at T~1550 with no food:
  Valkyrie start inventory in the source has a food ration, but "You don't have anything
  to eat" at T1544 (cause not checked). Prayed at T1547 (HP 1 -> 16, fixed).
- Pray at T1650 (100 turns after the first) gave "Thou art arrogant ... relearn thy
  lessons" (lost Wis, St): prayer timeout was not expired. GAME (learnings/prayer.md).
- Stood still and searched on Dlvl 1 with a bad loop; the stuck explorer used ~1500 turns
  on Dlvl 1 and never found '>'. SELF (frontier bug) and INTERFACE (no travel refusal help).
- Fainted from hunger at T~2400-3000, a newt killed it at T3017. Hunger was the cause.

## Life 2: seed 102 (dead, Dlvl 2, T3380, killed by a newt, Weak)

- Dlvl 1: visited-set fix worked; the level's '>' sat behind hidden passages; searching
  dead ends for ~340 turns found the way (run 19-20). Cost ~5 runs, ~500 turns. GAME.
- Dlvl 2: the explorer walked into a shop (general store), ate a shop food ration
  (shopkeeper: "You bite that, you pay for it!"). Fixed by skipping "for sale" food.
- Stayed in the shop region for ~1000 turns: the only exit was a door with a newt and
  blob in it; adjacency ignored ':' (newt) because it checked isalpha only. SELF.
  The newt killed the hero while it searched at HP 5 (prayed at T3317, healed to 21).
- Prayer rule: pray only 800+ turns after the last prayer (self-imposed).

## Notes to keep

- Valkyrie start in this build: check with `i`. (Not checked yet.)
- Solid rock is shown blank, so "unknown next to me" is not a frontier unless you
  stood on the square and its neighbours are still blank; use a visited set.
- `game.obs.hero` can be None; fall back to the '@' cell (`find("@")`).
- The mypy type-check needs `MYPYPATH=sdk mypy --strict`; `nhsdk run` counts even if
  the mypy check fails (runs 3 and 4 were lost to type errors).

## Life 3: seed 103 (dead, Dlvl 2, T2665, killed by a sewer rat)

- Dlvl 1 needed a closed door opened ('+'). Travel stops in front of doors; the
  explorer now opens them ('o' + direction) and kicks locked ones (^D). INTERFACE, fixed.
- Dlvl 2: the hero ate a kobold corpse (poisonous, Str loss) with a sewer rat adjacent,
  then died fighting at 0 HP. SELF: eating ran before the foe check. Fixed (fight first,
  no eating with a foe adjacent, no kobold corpses).

## Life 4: seed 104 (cap, Dlvl 3, T5012, alive when abandoned)

- Dlvl 1 took ~1700 turns: the explorer treated corridor bends as explored, so it searched
  dead ends that were not the way on; the way on was a door it had not opened. SELF/INTERFACE.
- Dlvl 2 took ~150 turns, Dlvl 3 was a closed room with no visible exit: about 700 turns
  of searching 20 turns at each candidate, no door found. GAME (hidden doors) and SELF
  (search candidates too broad).
- Prayers at T837, T1683, T3373, T4232 (all Weak; each one fixed hunger; no food eaten).
  Prayers 800+ turns apart were all heard ("well-pleased"/"pleased").

## Life 5: seed 105 (alive at the run budget, Dlvl 1, T1027 at last run)

- Explorer walks to every unvisited square next to unknown ground: about 1 game turn per
  travel call; 60 calls per run covered ~80 turns. INTERFACE: one travel call per square is
  slow in calls, not turns. Stopped at the run budget with the hero alive.

## Run budget

- The `nhsdk run` count is ~67 by my tally (mypy-failed runs count). Several runs went to
  debugging the explorer with diagnostic scripts; each cost one run.
