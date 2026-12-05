# b3sn2 lab log

Notes from each session: what you tried, what happened, what to try next.
Record what burned time, so the SDK and the knowledge base can improve.

## Session 1

- Goal:
- Observations:
- Next:

## Lives
- L1 seed 101: DIED, killed while resting (search x10 in loop) inside a fog cloud engulf ("laden with moisture"); depth/turn unknown (tombstone not printed by my script: it answered `cancel` at the "possessions identified?" prompt). SELF: my rest-loop ignored HP loss and being engulfed.

## Runs
- R1 create.py: n, select Valkyrie/human/lawful (gender menu skipped: Valkyrie female only). Fine, select-by-text worked.
- R2 c2.py: "Yes; start game", ack intro, "No, just start play". Fine.
- R3 play.py v1 (auto explorer w/ travel frontier): died (above). SELF. Lost the whole life to a bot bug, ~100 turns in.
- INTERFACE: mypy --strict forces `or 0` on every Stats field (all Optional); cost 2 failed type checks (no game runs).
- R4 create (seed 102). R5-R7 play.py v2: added door opening (travel says "That door is closed" and stops: INTERFACE/GAME, cost 1 run, travel does not open doors). Reached Dlvl4 by T316 at XL2.
- L2 seed 102: DIED T686 Dlvl4 (deepest 4), XL2, killed by a little dog (hostile). Not hunger. SELF: my low-HP "rest" branch, after HP loss, ran a blind F-hjkl loop (4 turns) instead of fighting the visible dog. Also SELF: dove to Dlvl4 at XL2.
- R8 die.py: answering the post-death prompts with n gave tombstone via game.ending - good. INTERFACE: `nhsdk run` crashed with InvalidAction (range) on press("F") when death prompt was open, my script did not check game.need.
- L3 seed 103: DIED T3772 Dlvl2 (deepest 2), XL4, killed by a sewer rat (+newt). Hunger: Hungry from T1515, no food at all in Valkyrie starting inventory (spear, dagger, small shield only), prayed once at Weak. SELF x3: (a) explorer wandered/searched ~2000 turns on Dlvl2 not finding `>`; (b) my go.py looped travel() 6x per target without checking for monsters biting me: 26 HP -> dead in 11 turns; (c) boulder-corridor "You hear a monster behind the boulder" blocked route.
- INTERFACE/GAME: `travel` repeatedly interrupted by a pet/monsters; "travel" does not open doors (GAME). Valkyrie has no food in this build (GAME; surprised me, cost the prayer).
- R9-R25ish: lots of runs on the same Dlvl2 map. Total so far ~25 runs.
- L4 seed 104: DIED T~2575 Dlvl2 (deepest 3), XL1 (level-drained by angry god), starved/fainting + jackal + kobold zombie. HUNGER: yes, main cause. Chain: Valkyrie has NO food; prayed Weak at T847 (worked), Dlvl3 was a closed map (hidden exit, ~900 turns of searching at dead end failed, XL2 only), Hungry T1610, Weak T2559, prayed again T2562 (1700 turns after first) -> angered god, lost a level (Xp 2->1, HP 16). Then my script prayed a THIRD time because prayed_at was a per-run global (SELF). Went up to Dlvl2 to look for food, fainted, killed.
  - GAME: prayer #2 after 1700 turns still too soon. Valk starts with no food in this build. Closed levels need hidden-door searching.
  - SELF: hunger plan: never ate a single corpse in 4 lives.
- ~36 runs used by here.
- L5 seed 105 (in progress): R~40-44. Added corpse-eating after kills + persistent prayer time file (bots/b3sn2/pray.txt). Dlvl3 arrival was a closed 3x3 closet with a hidden door (found by searching from each edge square, ~40 turns; GAME). Prayed at T1158 (Weak) and T2078 (Fainting, 920 turns later) - both worked. Ate lichen/jackal/giant rat/newt corpses -> Satiated T2186. Dlvl4 T2434 XL3. Valkyrie has no starting food (GAME).
- INTERFACE: `nhsdk run` has no persistent state between runs; every run restarts globals (SELF bug cost life 4).
- L5 seed 105: DIED ~T5500 Dlvl4 (deepest 4), killed by a straw golem while in werejackal (animal) form, Weak from hunger. HUNGER involved (Weak again; prayers at T1158, 2078, 3228, 4244, 5245; the T5245 one did not fix lycanthropy/hunger). Cause chain: caught lycanthropy ~T4500 (jackal bite, 'd' not distinguishable as were-creature, GAME), turned into jackal form with 5-9 HP (can't open doors, can't wield), my explorer did 3000 turns on Dlvl4 without finding `>` (SELF: bad exploration, travel avoids boulders and doesn't open doors; INTERFACE: no door/boulder-aware pathing), ~15 runs.
- ~60 runs used by here.
- L6 seed 106: DIED ~T1300 Dlvl? (1-2, not read; tombstone not captured), "You die from your illness" = food poisoning from a tainted corpse I ate (T983/1087/1229 ATE events; the 3rd was probably old or of a kill I did not make). Prayer had been used at T852 so it could not cure. Hunger was involved (prayed Weak at 852). GAME + SELF: my corpse rule did not check corpse age (killed-by-me within 40 turns was tracked, but travel + eating could still be later and I included 'x','a','F','j' letters).
- ~66 runs used.
- L7 seed 107: DIED ~T2700-3000, fainted from hunger and killed by a jackal; hunger was the root cause (prayers at T850, 1760, 2688; ate only one corpse at T1198). Deepest level not recorded (probably Dlvl 3-4). SELF: explorer too slow (hundreds of turns per level, searching dead ends), Valkyrie has no food so turn count = hunger clock.
- Total: 70 runs, 7 lives, all died. Biggest lessons: (1) no starting food; (2) explorer/pathing around doors, boulders and hidden exits; (3) never loop actions without checking HP/monsters; (4) persist state to a file between runs.
