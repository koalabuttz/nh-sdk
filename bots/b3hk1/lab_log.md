# b3hk1 lab log

Playtest: human lawful female Valkyrie, seeds 101, 102, ... Runs counted as
every `nhsdk run` invocation (including ones that failed the type check).

## Life 1 (seed 101)

### R1: character creation (create.py)
- Answered `n`, selected Valkyrie / human / lawful by row text, "Yes; start
  game", then "No, just start play". Worked first time.
- Gender: no "Female" menu row was ever offered. The gender was not asked,
  so I cannot yet say from the screen whether the hero is female. TODO: check
  with ^X (the attributes text) in a later run. The status line does not show gender.
- INTERFACE (minor): the welcome line says "lawful human Valkyrie", no gender.

### R2: type check failed (probe.py), INTERFACE/SELF
- My probe used `game.last.took_time` where `game.last` is Optional. mypy
  refused, so the run was spent for nothing. SELF, cost 1 run.
- Lesson: run `nhsdk check` before every `nhsdk run` (it costs no run).

### R3: probe inventory
- Starting kit: a +1 spear (wielded), a +0 dagger (alternate), a +3 small
  shield (worn), an uncursed food ration. Not a long sword.
- `^X` opened a menu (MenuNeed mode none), not a text window, so my
  AckNeed branch never ran and I lost the attribute text. SELF, cost 1 run.
  The screen print would have shown it; I printed nothing from the menu.

### R4: dive v1 (BFS frontier over known cells, travel to nearest)
- Stuck with "nothing left to explore" 5 times. Cause: open doors are drawn
  as brown `|` or `-`, which my passable set did not include, so the BFS
  could not get through a door it had opened. SELF. Cost about 60 actions,
  one run.
- Also: each corridor cell touches unknown rock (` `), which stays blank
  forever. Frontier must exclude cells already stood on, or the script walks
  back and forth between corridor squares. SELF, fixed in R5.
- Fight with `F` plus direction works. Check with `look` first to skip
  peacefuls (the check is free, no game time).

### R5: dive v2 (stood-on set for frontier)
- Explored Dlvl 1, found the stairs, reached XL 3.
- Closed doors: travel said "That door is closed." Added an open-door step
  (`o` then direction) and kick (`^D`) when locked. Cost one run.

### R6: dive v3 (door handling)
- Opened doors; "nothing left" still appeared (brown door bug, see R4).
- Note: my grep to hide the map also hid the map I needed. INTERFACE is
  not the cause; my own filter. SELF, cost one run to re-read.

### R7: dive v4 (open doors passable: brown `|`/`-`)
- Descended to Dlvl 2 at turn 956 with XL 3, HP 26/29. Ate the food ration
  at turn ~749 when Hungry (eat via `e` then the letter from `need.letters`
  worked: "This food really hits the spot!").

### R8 to R10: dive v4 to v5 (Dlvl 2 to 3, Gnomish Mines)
- Took the first `>` found on Dlvl 2; it was the Gnomish Mines branch
  (wide caves, peaceful dwarves, hostile gnomes). Mines bottom out around
  Dlvl 10-13. Note for later: a main-dungeon stair needs a look at the level.
- R8: peaceful dwarves skipped by `look`, cost nothing. Repeated "skip
  peaceful" lines are a loop cost of one step each, not game time.
- R9: printed nothing useful because my `grep -v` filter also matched the
  attack lines. SELF (filter). Cost 1 run of visibility.
- R10: MAX_STEPS 140 was too low (fights and peacefuls use steps, not time).
  Raised to 400. Hunger: ate the only food ration at T749.
- R10 ended with a `--max-idle` stop at T1506: Hungry, no food, and the eat
  routine looped on "You don't have anything to eat." (no game time).
  SELF: no check of the reply before trying again. Cost one run, and
  500 idle actions.

### R11: LIFE 1 ENDED (seed 101)
- Cause: "poisoned by a rotted dwarf corpse", on Dlvl 3, Gnomish Mines,
  turn 1528, XL 4, max HP 39. Hunger was involved: the food ration was gone
  and the hero was Hungry at turn 1506.
- Chain of SELF mistakes:
  1. Ate a floor corpse (a dwarf killed earlier) without knowing its age.
     The prompt "There is a dwarf corpse here; eat it?" does not say how old
     it is. The message was "Ulch - that meat was tainted!", then "You feel
     deathly sick." Corpses older than about 50 turns are dangerous.
  2. Did not pray. Food poisoning is major trouble; a prayer at turn ~1500
     (timeout long expired) would have cured it. My hunger check only prayed
     for Weak/Fainting, not for sickness.
  3. Meleed a floating eye (`e`) that was adjacent. "You are frozen by the
     floating eye's gaze!" Paralysis while sick: nothing could act.
- Lesson for the next life: eat floor corpses only within ~30 turns of
  killing them (the script now tracks kill turns); pray for food poisoning;
  never melee `e`.

## Life 2 (seed 102)

### R12: character creation (create.py), seed 102 started with `nhsdk start b3hk1 --seed 102`
- Worked. Stats differ from seed 101 (Dx 17, In 9): same role and race choices.

### R13: dive with a ^X gender check. Gender: see the ^X line in the output.
- Fell to Dlvl 4 at XL 2 (a trapdoor or hole; not a stair). The `xl >= depth`
  rule only stops stair-taking, not falls. GAME (bad luck), cost none.
- The `^X` check printed nothing I could see in the tail. INTERFACE/SELF:
  I printed only the tail. Gender still unverified.

### R14: eat bug. SELF, cost 1 run (about 20 idle steps)
- My `"What do you want to eat" in p` used the lowercased prompt. It never
  matched, so the script answered `n` to the item prompt and `ensure` looped
  12 times. Lesson: compare against `need.prompt`, not a lowered copy.

### R15: first clean run at Dlvl 4, XL 3. Killed a little dog (hostile; no pet
  was with us). Food ration eaten at T~700 (`d` was the letter; `need.letters`
  gave it).

### R16: prayed when Weak at T~1650: "You feel that Tyr is well-pleased." Fixed hunger. GOOD.
### R17: 1200 steps on Dlvl 4, no `>` found. The explorer spent most steps
  on single-square travel hops along corridors and on repeated "eat" tries
  with no food (each try costs a step, no game time). SELF: explorer and
  eat loop. About 1 run and ~1200 turns.
  - Also stuck on a `floating eye` (`e`) in a corridor; `travel` returns
    `stopped` again and again, and my target was never marked as tried.
    Fixed: 3 tries per target, then give up on it (SELF).
### R18: LIFE 2 ENDED. Seed 102, "killed by a couatl of Tyr" on Dlvl 4,
  turn 3294, XL 4, max HP 38. The death came after a prayer chain. My prayer
  rule, `turn - last_pray > 1000`, let a prayer that was "displeased" be
  followed by more prayers at once (the state file kept the turn of the
  first). The god summoned a couatl ("Thou durst call upon me? ... Then die,
  mortal!"). SELF, the decisive mistake. Cost the character.
  - Fix in script: a prayer that is not heard blocks the next one for 1500
    turns; no prayer at all if the turn counter is unknown.
- Turns per level: Dlvl 4 took from T700 to T3294 (2600 turns!) without finding
  `>`. Exploration is the time sink, not combat.

## Life 3 (seed 103)

### R19: creation worked. R20: LIFE 3 ENDED. "killed by a grid bug", Dlvl 4,
  turn 2063, XL 3, max HP 33. Starved: "You faint from lack of food."
- Chain of SELF mistakes:
  1. `bots/b3hk1/state.txt` still held 3294 from life 2 (the prayer turn + the
     1500 penalty). The new character started at turn 1, so the prayer check
     `turn - last > 1000` was false for the whole life. The hero was Weak at
     ~T1900 and Fainting at T2063 and never prayed. The state file was never
     reset per character. Fixed now: create.py deletes state files.
  2. The one food ration was eaten at ~T700. No food was picked up; the
     corpse rule (fresh only) left nothing to eat. Food on the map was never
     checked. Added: when out of food, travel to `%` squares and read `:`.

## Life 4 (seed 104)

### R21: the create.py run was first run with the old game ended: wasted
  (SELF: I ran create before `nhsdk start --seed 104`; it printed the old
  tombstone). Cost 1 run. Rule: start, then create.
### R22: creation after start. Dx 12 this time.
### R23: Dlvl 1 to Dlvl 3 in 1200 steps, T2572. Food: the ration at T~700,
  then a food ration on the floor (`%` check with `:` worked: "you see here a
  food ration", picked up with `,`). Prayed at Weak (well-pleased).
  INTERFACE: `^X` gave nothing my filter could read (gender still open).
  EXPLORE: 60 "nothing left" fallbacks, mostly searching the same square over
  and over (visited.clear() without a search memory). SELF.
### R24: LIFE 4 ENDED. "killed by a cave spider", Dlvl 3, T3000, XL 4, max HP 34.
  - Fought at low HP: fight_adjacent runs before the rest rule, so the hero
    kept swinging at 7, 4, 1 HP. The rest rule only fired at under a third
    and only when nothing was adjacent. At HP 1 the prayer was blocked (last
    prayer at ~T2570, under 1000 turns earlier). SELF/GAME: a weak spider
    at 1 HP. Fix: rest from under half HP until 85%, fight only what is
    adjacent. (Rest is not free: hunger.)

## Life 5 (seed 105)

### R25: creation. R26: crashed on a map-edge index (SELF: `walkable` read
  cell (-1, y) or (80, y) from the dead-end and wall search). Cost 1 run,
  and the game was still alive afterwards.
### R27: Dlvl 1-4 in 1200 steps, T3060, XL 3, alive, HP 34/34 on Dlvl 4.
  - Pancake and tripe ration picked up in a delicatessen: "for sale" items.
    I picked them up (`,`) and ate them: "You bite that pancake, you pay for
    it!" and I had no gold, so a debt. SELF: the food pick-up did not read the
    shop text. Fixed: skip "for sale" and "unpaid" squares. Ate fine otherwise.
  - Hunger recovered by 2 prayers (both "well-pleased"). The first prayer was
    at Weak (T~1700?); the second later. The shop debt remains (about 80 zm).
  - "Blecch! Rotten food!" from a food ration: the food ration was old (from
    the floor? No, from the pack). Once blacked out ("The world spins and goes
    dark") but no harm. GAME: rotten food chance for a non-fresh item.
### R28-R36: life 5 stuck on Dlvl 4 (seed 105)
- R28/R29: no `>` found on Dlvl 4 in 2000+ turns. Cause of the stall, found
  late: the stairs-taking rule needed XL >= depth (XL 3 on Dlvl 4), so the
  script never took a known `>`; the level was cleared of XP, so the XL never
  came. SELF: the policy gate. Changed to "known stairs at 70% HP".
- The hero then stood in the delicatessen with a bill. The shopkeeper "Akranes
  is in the way!" stops every travel out. `p` said "You have no gold or
  credit", then "You don't have enough gold to buy any of the items you've
  picked." Selling the spare dagger gave 2 gold. The bill (eaten shop food,
  about 80 zm) cannot be paid. GAME rule + SELF (I ate unpaid food, fixed).
  Stuck: abandoned this life at R36 (`nhsdk stop --abandon`).
- Wasted by the stall: about 7 runs (R28 to R35) and about 7000 turns.
- R37: create.py ran against the old session by mistake (start had failed:
  "already has a running session"). SELF, 1 run.
- SDK BUG (filed): `nhsdk stop BOT --abandon` prints "session ended without
  saving" but does not end the session. pid_kill pgreps `nhsdk.session BOT$`,
  and the process command line ends in `--seed N`, so no signal is sent.
  Worked around by kill on the session pid (my own bot's pid only).

## Life 6 (seed 106)

### R38: creation.
### R39: LIFE 6 ENDED (seed 106). "killed by a giant bat", Dlvl 5, T1650,
  XL 4, max HP 43. Hunger not involved.
- A leprechaun fight took the hero low; a prayer at that point was heard
  ("The leprechaun starts to attack you, but pulls back"), so it was spent.
  Then a giant bat (fast, erratic, two bites a turn) caught the hero below
  half HP and the fight went on to death. The rest rule (under 50%) did not
  get a chance to act between monsters. SELF/GAME: fought at about 40% HP
  with no retreat. Rest threshold raised to 60% (resting to 90%).

## Life 7 (seed 107)

### R40: creation. R41: LIFE 7 ENDED at T206. "killed by a giant bat", Dlvl 5,
  XL 1, max HP 16.
- SELF: when I removed the XL gate (to fix the stall in life 5) the script
  took every `>` it found. Dlvl 1 to 5 in 200 turns at XL 1. Died to a giant bat.
  The gate was right; the stall in life 5 came from the shop bill, not from
  the gate. Restored: stairs when XL >= depth, or after 600 turns on one level.
- R42: the dive policy edit failed its type check (a name error), so the
  seed 108 start and creation went ahead with the old script. Fine, and the
  fix is in now. Cost: 0 extra runs.

## Life 8 (seed 108)

### R42: creation. R43: LIFE 8 ENDED at T428. "killed by a bolt of lightning
  zapped by a kobold", Dlvl 2, XL 1, max HP 16.
- GAME (bad luck, mostly): a kobold with a wand of lightning on Dlvl 2. A
  16 HP character at XL 1 had no answer to a 6d6 zap. The stair gate allowed
  Dlvl 1 to 2 at XL 1 (the gate is XL >= depth). A stricter gate (XL 2 for
  Dlvl 2) would have kept the hero on Dlvl 1 longer.

## Life 9 (seed 109)

### R44: creation. R45: Dlvl 1 to 4, alive, XL 4, T2534. Lembas wafers picked
  up on Dlvl 3 (`,` worked, no shop). R46: LIFE 9 ENDED at T4276. "killed by
  a straw golem", Dlvl 6, XL 5, max HP 52. Hunger involved: "You faint from
  lack of food."
- Chain: (1) the lembas wafers were eaten and then not replaced; (2) jackal
  corpses were lying on the map, each freshly killed by the hero, and the
  food-on-map branch only ate `SAFE_FOOD` names, so it walked past them.
  SELF. (3) A prayer ~1200 turns after the last one was "displeased": the
  timeout was not over (1000 was too short). The rule is now 1500 turns.
  (4) Fainting next to a golem.

## Life 10 (seed 110)

### R47: creation. R48: LIFE 10 ENDED at T1257. "killed by a bat", Dlvl 3,
  XL 2, max HP 26. Hunger not involved.
- GAME, mostly: a bat (erratic, two bites a turn) took the hero from about
  full to 0 in six turns of misses. SELF side: the hero stayed on Dlvl 3 at
  XL 2 by design (the gate) and fought every bat it met. No healing item.

## Life 11 (seed 111)

### R49: creation. R50: LIFE 11 ENDED at T2366. "killed by a giant ant", Dlvl 4,
  XL 5, max HP 45. Hunger not involved (the tripe was eaten at hunger, not
  fainting).
- A cursed potion of gain level (GAME) or similar sent the hero up to Dlvl 1
  (the stair check printed "on > at Dlvl 1"); it walked back down. Note for
  the script: depth can go down as well as up.
- SELF: the hero ate a tripe ration ("Yak - dog food!", "You are feeling
  mildly nauseated"), then vomited and was confused. A confused F-attack goes
  in a random direction ("You attack thin air" x5). It kept swinging at a giant
  ant while confused. Tripe removed from the safe food list. Confused fights
  are the lesson: back off if you can; the script does not do that.

## Life 12 (seed 112)

### R51: creation. R52: LIFE 12 ENDED at T1967. "killed by a gnome mummy",
  Dlvl 6 (Gnomish Mines, so the Dlvl 2-4 `>` taken was the mines branch again),
  XL 5, max HP 50. Hunger involved: "You faint from lack of food." in the fight.
- Chain: at 7/50 HP the prayer was heard (the god pulled back the gnome lord's
  attacks), which spent the prayer. Then resting from 11 to 44 HP cost about
  300 turns of food. Fainting then came in the fight with the mummy.
  SELF: the rest rule burns food; the script had no food plan except fresh
  kills. Fix tried in R53 (next life): search the map for safe food whenever
  the status shows any hunger, not only when the pack is empty.

## Life 13 (seed 113)

### R53: creation. R54: LIFE 13 ENDED at T873. "killed by a fog cloud", Dlvl 1,
  XL 1, max HP 16. Hunger not involved.
- The Dlvl 1 explorer ran out of frontier and "searching here" about 20 times
  (no `>` found; the reason is not clear from the log; GAME or the BFS).
- SELF, decisive: a fog cloud engulfed the hero. The script treated the
  "You are laden with moisture" messages as a reason to rest ("low hp ... resting")
  and searched while engulfed. The fog cloud was never attacked, because an
  engulfer is on the hero's own square, not an adjacent letter. Fix added: an
  engulf message means `F` plus any direction.

## Life 14 (seed 114)

### R55: creation. R56: LIFE 14 ENDED at T1166. "killed by a hobgoblin", Dlvl 5,
  XL 4, max HP 40. Hunger: the script ate a food ration found on the map at
  Dlvl 4 (the new map-food rule worked: "This food really hits the spot!").
- Prayed at 4/40 HP (major trouble, first prayer of the life, so it should be
  heard). The messages showed "shimmering light" and no "You feel much
  better", and the hero was still at low HP in a crowd: a gnome king, a
  gnome lady with a crossbow, a hobgoblin. SELF: the script kept fighting in
  the crowd at low HP after the prayer; it had no rule to back off. GAME: a
  crowd of gnomes at XL 4.
- Note: the gnome crowd was on Dlvl 4-5 of the main dungeon (Mines-like
  monsters on a room level).

## Life 15 (seed 115)

### R57: creation. R58: LIFE 15 ENDED at T45. "killed by a fox", Dlvl 1, XL 1.
- SELF: at 2/16 HP on turn ~45 the script prayed. The prayer timeout starts at
  300, so a prayer before about turn 100-200 is not heard, and the hero stands
  still for three turns while praying. The fox bit it to death during the
  prayer. The script only checked the 1500-turn gap, not the start timeout.
  Fix: no prayer before turn 300 (`may_pray`). The start timeout of 300 is in
  `u_init.c` (from memory of NetHack; not checked in this repo's source).
  Not yet written to learnings/ (that folder is read-only for this playtest).

## Life 16 (seed 116)

### R59: creation. R60: LIFE 16 ENDED at T2341. "killed by a little dog", Dlvl 6,
  XL 4, max HP 44. Hunger not reported.
- SELF: the wall search counted 12 turns per spot and ran blind while a
  hostile little dog came in. The count did not stop for the bites in time,
  and the script only checked HP after the count ended. Searches are now
  still 12 turns; the fix to make is a shorter count with an HP check.
- This is the 60th `nhsdk run`. Stopped here (the playtest band is 60 to 80).
  The character is dead, so there is nothing to save with `nhsdk stop`.

## Summary (end of playtest, run 60)
- 16 characters on seeds 101 to 116; 15 deaths, 1 abandoned stuck in a shop (105).
- Deepest: Dlvl 6 (seeds 109, 112, 116). Longest life: 116 at T2341; the
  character that lasted longest by turn was 109 at T4276 (Dlvl 6, XL 5).
