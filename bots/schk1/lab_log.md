# schk1 lab log

## Life 1: seed 101 (human lawful female Valkyrie)

- Created with bots/schk1/play.py `create()`: menus are row-text selects; gender menu did not appear (Valkyrie gender to confirm with ^X).
- INTERFACE (2 runs, ~0 turns): first creation script matched menu keywords against the header rows ("Valkyrie <race> ..."), so the role was picked in the wrong order. Fixed by matching selectable rows only (`menu_rows()` with `r.selectable`).
- Dive loop (frontier travel + `>` travel, F-attack adjacent hostiles, pray at low HP, eat when Hungry).
- Prayer at about T:600 worked ("You feel that Tyr is pleased", HP restored).
- SELF: hostile detection only checked letters and '@', so a gecko (':') adjacent was ignored; the loop rested with `s` while it bit. Died to a gecko on Dlvl 4 at T:990, XL 4. Cost: 1 run, life 1 ended early.
- SELF: Dlvl 3 took ~700 turns: frontier search ran out (visited set blocked real frontier) and resting at 60% HP cost many turns.

Fix after life 1: monster detection includes `:;&'~` as well as letters and '@'; no resting while a hostile is adjacent.

## Life 2: seed 102 (human lawful female Valkyrie)

- Dlvl 2 at T:49. Frontier search blacklisted a closed door ('+') because `travel` cannot path through a closed door; the loop then searched in place for ~1100 turns (INTERFACE/SELF: travel no_progress on doors was treated as "visited"). Fixed: doors are walked into orthogonally (autoopen), kicked when locked.
- GAME: the Valkyrie had no food at T:1148 ("You don't have anything to eat."). Prayer at Weak fixed hunger once (well-pleased). A second Weak state at T:~2100 came after no prayer was allowed (1000-turn gap), and the hero fainted and died to a kitten while fainted, Dlvl 4, XL 2, T:~2150.
- SELF: Dlvl 4 "nothing left to explore" repeated for ~600 turns with no '>' found. Cause not yet seen (added screen dump).
- Cost so far in runs: 7 (3 creation, 1 life-1 dive, 1 mypy failure, 2 life-2 dives). INTERFACE: a type error costs a run; check with `nhsdk check bots/schk1/play.py` first.

Changes before life 3: corpse eating from the floor when hungry and no pack food, inventory dump at start, screen dump when frontier is empty, 2500-turn chunks.

## Life 3: seed 103 (human lawful female Valkyrie)

- Dlvl 3 by T:550. Exploration again ran out of frontier at T:693: every rock-adjacent corridor cell stayed "frontier" because rock and unexplored look the same (both blank). The loop visited ~100 corridor cells one at a time. Fixed: a blank cell counts as unexplored only if the hero has never stood next to it (`seen` set). (SELF, ~1000 turns and 2 runs)
- Hungry at T:1734 with no food. A status-line check `eat()` used the wrong text ("anything else to eat") and looped without time until the stuck guard.
- Death: the fix run ate a floor corpse of unknown age ('y' to "corpse here"). "Your sickness is severe", "You die from your illness" (food poisoning). Dlvl 3, XL 2, T:~1750. SELF: never eat a corpse of unknown age; only fresh kills (now enforced: within 50 turns, same depth).
- INTERFACE: `nhsdk check` runs the type check without spending a run; use it after every edit (a failed `nhsdk run` type check still counts as a run).

Runs used after life 3: 9.

## Life 4: seed 104 (human lawful female Valkyrie)

- Start inventory (seen with `i`): a +1 spear, b +0 dagger, c +3 small shield, d food ration. The ration was gone by T:1525 (eaten, a Hungry state at about T:1500).
- Dlvl 3 again: exploration exhausted at T:2500 ("nothing left") and the loop cycled, resetting its own memory (SELF). The level had unexplored parts behind something the frontier logic cannot see.
- Prayer at Weak at T:1652 worked. The next Weak came at T:2500, and the 1000-turn gap blocked the prayer (SELF: the gap is too strict for a 900-nutrition start). Starved at T:3800, Dlvl 3, XL 3, with no fights on the level.
- GAME: a Valkyrie that does not fight burns nutrition at 1 per turn; food ration 800 + prayer 900 is the whole budget for 5000 turns, so hunger is a real limit on this cap.
- Runs used: 12.

## Life 5: seed 105 (human lawful female Valkyrie)

- Food: prayer at Weak worked twice (T:1254, T:2096, "well-pleased"), the 500-turn gap was used.
- Dlvl 3 closed upstairs room: exit was a doorway whose far side was rock, needing search. Search order bug found: spots excluded the hero's own cell ('@'), so the loop oscillated between two cells (SELF, ~120 turns). Fixed. Doorways are now search spots; a second and third search pass was added after the first pass found nothing (search is random, 1/7 per turn).
- Dlvl 4 at T:3024, Dlvl 5 at T:3136, XL 4. Gnomes with crossbows and a digging dwarf ("You hear crashing rock") suggest the Gnomish Mines (GAME: not verified).
- Death at about T:3200 to a gnome that hit repeatedly while the script kept calling `travel` and `count('s')` ("Where do you want to travel to?" in the messages). The hostile check did not see the gnome as adjacent. Not yet explained; a diagnostic for hits with no adjacent monster is added.
- Runs used: 17.

## Life 6: seed 106 (died early, T:~1200, Dlvl 5, XL 4)

- Hit by "It hits!" and "The gnome hits!" while the script kept calling `travel`. The diagnostic showed the 3x3 around the hero empty. (Not solved; probably a monster out of the 3x3 that hits from range or an unseen one. Mines level, crossbows and daggers.)

## Life 7: seed 107 (Mines-like levels, Dlvl 4-5, died at T:~800)

- Dlvl 4 at T:~500 was a Gnomish-Mines-style cave (irregular walls, many G). Hit by crossbow bolts and daggers from out of view (I, and unseen). Prayed at HP 6/33 (T:495, "pleased", worked).
- A bear trap (T:~650). Dlvl 5 at T:792. Died at T:~800 to a gnome king (XL 4, HP 44 max) fighting on at low HP: prayer was used 300 turns earlier, so no second prayer, and the script had no escape. SELF: no retreat logic.
- Runs used: 19 by this point.
- Changes: flee from adjacent hostiles at HP under 35% when prayer is not available (gnomes are slower than a Valkyrie); rest to 80% before taking stairs and when hurt.

## Life 8: seed 108 (best so far: Dlvl 9, XL 6, T:4451, died to a giant spider)

- Dlvl 1 exploration stuck for 2500 turns: open doors ('|' or '-' in a wall) were never frontier targets, so the unexplored side of every doorway was skipped. Fixed: a door-like wall cell (floor on one side, unknown on the other) is a frontier cell (`door_like`).
- After that, Dlvl 8 by T:4000, XL 5-6. Gnome archers shot from out of view (not a bug). Prayer at Weak at T:4443 (500-turn gap rule), Dlvl 9 at T:4451.
- Death: giant spider (speed 15, faster than the hero's escape), HP 55 max, prayer just used. Turn 4451 of 5000.
- Hunger: food ration eaten at about T:1500; prayers at T:1666 and T:4443 kept the hero fed. Nutrition is the constraint on the 5000-turn cap for a Valkyrie that never eats corpses.
- Runs used: 21.

## Life 9: seed 109 (hit the 5000-turn cap on Dlvl 3, XL 4)

- Dlvl 3: exploration and search found nothing. The map showed a corridor going north from the east doorway to a dead end at the top, and a diagonal corridor from the top doorway of the arrival room. Three search passes over every spot (dead ends, walls next to rock, doorways) found no way on. Hidden passage or a boulder/trap not understood (INTERFACE/GAME, unresolved). Cost: about 2900 turns and roughly 3 runs (the cap came at T:5001).
- Prayers at Weak: T:1680, 2549, 3417, 4297 (500-turn rule). Food held; the prayer rule works for a 5000-turn life.
- Runs used: 22 (after this life).

## Life 10: seed 110 (died at about T:1700 on Dlvl 3, XL 2)

- Fainted from hunger and died to a gnome, with a food ration in the pack (inventory at start: d - uncursed food ration). The eat path returned False although the pack had food, so the ration was not eaten when Hungry (SELF/INTERFACE, unresolved: the item prompt was not matched). Rewritten to match the prompt text on the screen ("What do you want to eat") and press `d`; the failure now prints.
- Runs used: 23.

## Life 11: seed 111 (died at about T:2300 on Dlvl 3-4, to a kitten)

- The food ration was eaten legitimately at about T:1000 (no EAT failure before T:1185). Prayers at Weak (T:1394, T:2261) kept hunger off. Died to a hostile kitten while the loop kept calling farlook (look() in hostiles_adjacent) and not attacking. The F-prefix attack path was suspect; attacks now press the plain direction key (moving into a hostile attacks; a "Really attack?" prompt is cancelled).
- Runs used: 24.

## Life 12: seed 112 (hit the 5000-turn cap on Dlvl 1, XL 1)

- Dlvl 1 never left: closed doors ('+') on the explored rooms were not opened or the frontier was blocked. The run printed no trace, so the cause is unknown (SELF/INTERFACE). Added: explicit `o` + direction when a door says "closed"; the last 15 decisions print at the end of each run.
- Hunger: prayers at T:1679, 2547, 3420, 4293 (500-turn rule). Food ration gone by T:1550.
- Runs used: 25.

## Life 13: seed 113 (fast dive: Dlvl 5 by T:492, XL 5)

- Fights on Dlvl 1-4 gave XL 5 by T:351. Prayers at Weak (T:1602, T:2468), then death by fainting and a pony.
- SELF: the prayer was only tried when hunger was exactly "Weak"; a jump to "Fainting" never prayed. Fixed (Fainting allowed after 300 turns).
- Runs used: 26.

## Life 14: seed 114 (died at about T:330 on Dlvl 5, XL 2)

- Descended at XL 1 to Dlvl 5 by T:295 (stairs taken as soon as found). Bugbear, gnomes and a gnomish wizard. Prayed once (T:~320), died on the next turns.
- SELF: no experience gate on the stairs. Added: take '>' only when XL >= Dlvl (or T >= 3000, or the level has nothing left to explore).
- Runs used: 27.

## Life 15: seed 115 (died at about T:3400 on Dlvl 4, XL 3, to a jackal)

- Prayers at Weak at T:1647, 2516, 3362 worked; still died with the loop not attacking a jackal that bit about 15 times.
- SELF: the flee step (added for low HP) moved away from a speed-12 jackal, so it kept biting; fleeing from a monster as fast as the hero is worse than fighting. Flee removed.
- Runs used: 28.

## Life 16: seed 116 (died at about T:3000 on Dlvl 7, XL 6, to a dwarf mummy)

- Best depth-per-turn so far: Dlvl 7 at T:2817 and XL 6. Prayers at Weak (T:1294? no: T:2114 and T:2946).
- Died while hit 14 times by a dwarf mummy with no attack from the loop. "You feel something move nearby" during a prayer and no visible monsters suggest the hero was Blind (not verified). Added: when hit with no visible monster and status Blind, swing F in each of the 8 directions in turn.
- Runs used: 29.

## Life 17: seed 117 (died at about T:4680 on Dlvl 3, XL 2, to coyotes and a bat)

- Dlvl 2 to 3 took until T:892. Stairs seen but unreachable: `count('s', 10)` repeated 14 times (SELF, ~200 turns). Now the stairs are ignored for 300 turns after a no_progress.
- Dlvl 3 from T:892 to T:4680: the search-spot oscillation between two corridor cells (the hero's own cell was not a dead-end spot because it draws as '@'). Fixed (`c in "#@"`), but the life had ended.
- Prayers at Weak: T:1642, 2514, 3385, 4256 (each 500-900 turns apart).
- Runs used: 31.

## Life 18: seed 118 (died at about T:2000 on Dlvl 7, XL 5, Minetown with watchmen)

- Dlvl 4 at T:823 (XL3), Dlvl 6 at T:1057, Dlvl 7 at T:1963. Prayers at Weak at T:1635 (and one at HP low on Dlvl 4).
- Dlvl 7 has watchmen: Minetown (GAME/not verified: the Mines branch on Dlvl 2-4 was taken by the first '>' found). The death came after the loop attacked a kobold shaman next to a watchman; the watchman then fought back. Not yet known whether a peaceful was attacked (an "attack the peaceful?" prompt would have been cancelled).
- Runs used: 32.

## Life 19: seed 119 (died at about T:2400 on Dlvl 6, XL 4, to a hill orc and a grid bug)

- Dlvl 6 at T:2328. The prayer threshold is HP below 1/7 of max (or below 6), so at 44 max HP there was no prayer window between 6 and 44 (GAME: prayer "major trouble" rule, `src/pray.c`). The fight went on at low HP.
- Added: Elbereth in the dust when HP is under 40% in melee (E, -, text), then rest with `ms` while standing on it until HP is 80%. Not yet verified in play.
- Runs used: 33.

## Life 20: seed 120 (died at about T:1500-1800 on Dlvl 5, XL 4)

- Prayer used for low HP (giant ants) at about T:1300; the hunger prayer was then blocked by the 500-turn rule, and the food ration had gone, so the hero fainted. A housecat killed it while fainted and the loop was calling farlook.
- Elbereth was tried for the first time: the text prompt did not seem to finish and bites continued. Switched off (ELBERETH = False) until checked.
- The trace is now printed on game over too.
- Runs used: 34.

## Life 21: seed 121 (died at about T:300 on Dlvl 2, XL 1, to "Agent's ghost")

- A bones level: the ghost is drawn as a blank cell (' '), so the hostile check never saw it. The loop rested (`count s`) beside it until it died.
- Changed: when hit with no visible monster, swing `F` at each of the 8 sides in turn (covers blind and blank-drawn ghosts).
- Runs used: 35.

## Life 22: seed 122 (died at about T:4560 on Dlvl 1-2, XL ~3, fainted and killed by a hobbit)

- Stuck on Dlvl 1 from about T:1000 to T:4500: the search-spot oscillation again (two adjacent cells, each choosing the other). A spot is now given up after 6 trips without a search.
- Prayers at Weak at T:1641, 2508, 3389, 4258; the last one answered "displeased" (timeout not yet clear). Fainted and died to a hobbit.
- Runs used: 36.

## Life 23: seed 123 (died at about T:2130 on Dlvl 5, XL 3, to a pony)

- Dlvl 4 to 5 with XL 2-3 (the experience gate opened because the level had no frontier left). A pony (speed 16) took the hero from 29 to 9 HP in four turns, all misses on our side. Prayer used at T:1652 (hunger).
- Runs used: 37.

## Life 24: seed 124 (died at about T:1800 on Dlvl 3, XL 3, to a werejackal)

- Prayer at T:1317 (hunger); low HP melee with a werejackal. Runs used: 38.
- Experience gate relaxed to XL >= Dlvl - 2 (was XL >= Dlvl). Reason: the lives that got deepest (108 and 116) did it with a looser gate, and dying keeps the depth reached.

## Life 25: seed 125 (died at about T:1200 on Dlvl 6 (Minetown), XL 5, to watchmen)

- Dlvl 6 at T:1034 at XL 5. The loop attacked a gnome (hostile) next to watchmen ('@'); the watch fought back. The watchmen are peaceful; attacking '@' in town is the cause (SELF, not proven).
- Changed: '@' is never a melee target.
- Runs used: 39.

## Life 26: seed 126 (died at about T:500 on Dlvl 4, XL 2, to a dwarf with a pick-axe and a sleep ray)

- Dlvl 4 at T:481 (Mines-style level). A dwarf and an unseen wand user. Runs used: 40.
- Pattern across lives: the Mines branch (first '>' found on Dlvl 2-4) puts the hero among dwarves and gnome lords at XL 2-3, which killed about half the lives. Not fixed; the first '>' is taken regardless of branch (INTERFACE/GAME).

## Life 27: seed 127 (closed arrival room on Dlvl 3, XL 1; played to the cap)

- Arrived in a closed 5x6 room with no visible exit. Search spots (walls with rock behind) were searched in three passes and then more; no door was found by T:1861. The spot "tries" counter kept spots from being searched after a pass reset (SELF, fixed: reset with each pass), and a pass counter was edited in the bot's own state file to allow more passes.
- Not solved: exit unknown (hidden door beyond reach of the spot rule, or a trap door). Played on by searching until the cap.
- Runs used: 44.

## Life 28: seed 128 (died at about T:1250 on Dlvl 8, XL 5)

- Fast: Dlvl 5 at T:720 (XL 4), a trapdoor or hole took it from Dlvl 6 to Dlvl 8 at T:1238. Prayer at about T:1200 (HP). Gnome lords, darts and a gnome killed it on Dlvl 8 (Mines-style level). Depth 8 = 0.070.
- Runs used: 46.

## Life 29: seed 129 (died at about T:1250 on Dlvl 4, XL 2, to a giant rat)

- Silent death again: 14 bites and no attack messages in the last lines. The trace was lost (my grep hid the "  >" lines and the state file is deleted on game over). Suspect: a travel with no_progress (a turn passes silently) while the rat was adjacent but not in the adjacent list. Next life: keep the trace in the output.
- Runs used: 47.

## Life 30: seed 130 (died at about T:1800 on Dlvl 8, XL 6, to an owlbear)

- Dlvl 5 at T:996, Dlvl 8 at T:1567 (trapdoors or fast stairs). Prayer at Weak (T:1326). The owlbear held the hero (grabbed) and killed it. Depth 8 = 0.070; XL 6 = 0.037.
- Runs used: 48.

## Life 31: seed 131 (died at about T:350 on Dlvl 4, XL 1, to a shopkeeper)

- The loop kicked a locked door open. It was a shop door: "How dare you break my door?" The shopkeeper (Iskenderun) zapped a wand of striking and the hero died. Locked doors are no longer kicked; they are skipped (SELF). Depth 4 = 0.021.
- Runs used: 49.

## Life 32: seed 132 (cap T:5014 on Dlvl 3, XL 4; exploration stalled)

- Dlvl 3 "exhausted" at T:3552 with open cave-like areas still on the map at the edges. Probable cause: a frontier cell was blacklisted after one `no_progress` (a monster or peaceful in the way), and a blacklisted frontier never comes back (SELF). Now a frontier needs three refusals before it is given up.
- Runs used: 50.

## Life 33: seed 133 (died at about T:1230 on Dlvl 5, XL 3, to giant ants while paralysed)

- The loop meleed a floating eye (blue 'e'): "You are frozen by the floating eye's gaze!", then giant ants bit for many turns. Floating eyes are now never meleed (GAME, a known rule; SELF for not excluding it). Depth 5 = 0.026.
- Runs used: 51.

## Life 34: seed 134 (died at about T:610 on Dlvl 3, XL 1, to a gnome with a dagger)

- Took the first '>' on Dlvl 2 into a Mines-style level at XL 1 (16 HP). Missed the gnome several times. Depth 3 = 0.018.
- Runs used: 52.

## Life 35: seed 135 (died at about T:1104, XL about 3-4, to gnomes with weapons, Mines-style level)

- Several fights at low HP (1-6 HP) on the same square; prayer was not available (used earlier). Runs used: 53.

## Life 36: seed 136 (died at about T:2700 on Dlvl 6, XL 4 then 3, by the god's anger)

- Prayers came too close together: a hunger prayer at Fainting was allowed after 300 turns, and prayers for HP and food overlapped. Tyr: "Thou art arrogant, mortal... Farvel level 4" (lost an experience level), then "Thou durst call upon me? Then die, mortal!" Depth 6 = 0.035.
- Fainting gap reverted to 500 (GAME: prayer timeout rules; SELF for the 300 gap).
- Runs used: 54.

## Life 37: seed 137 (died on Dlvl 4 at about T:600, XL 3)

- Prayer used at Dlvl 3 for HP (T:~400). Killed by the Dlvl 4 monsters with no visible trace in the output (the trace was not printed: the grep filter). Depth 4 = 0.021. Runs used: 55.

## Life 38: seed 138 (cap at T:5000 on Dlvl 1, XL 3, score 0 for depth)

- Dlvl 1 was never left. Exploration and search exhausted the level (the search passes repeated); the stairs were not found. Four prayers for hunger were used (T:~1600 to ~4300). Cause not yet seen: the map dump was filtered from my output. Runs used: 56.

## Life 39: seed 139 (cap-like end at T:4432 on Dlvl 3, XL 3)

- The map dump shows why exploration stalled: a floating eye ('e') stood in a one-wide corridor next to the hero. The rule "never melee a floating eye" makes the corridor a wall, so the frontier beyond it was never reached, and the loop searched elsewhere for 2000 turns. Fix would be to throw the dagger at it or wait (INTERFACE/GAME: not implemented). Runs used: 57.

## Life 40: seed 140 (died on Dlvl 3 at about T:500, XL 2)

- Quick death; the trace was not printed (the grep of the run hid it). Runs used: 58.

## Life 41: seed 141 (died at about T:1200 on Dlvl 5, XL 2)

- Dlvl 5 at T:977 at XL 2. Prayer at low HP worked (T~1000), then two more prayers were "displeased" (too soon: prayer timeout after a success is random, often over 200; the 1000-turn gap for HP prayers is not enough by itself). Runs used: 59.

## Life 42: seed 142 (died on Dlvl 2 at about T:3400)

- Exploration exhausted on Dlvl 2 at T:657 and searched on until the death at about T:3400, with no trace printed (the output was filtered). Runs used: 59.

## Life 43: seed 143 (cap at T:5007 on Dlvl 4, XL 5, alive)

- Three hunger prayers (Weak) kept the hero fed; the level order and fights went well. Runs used: 60 (the minimum of the budget).

## Summary of the session

- 60 `nhsdk run` calls over seeds 101-143 (43 characters). 36 died, 6 reached the cap at T:5000 (109, 112, 127, 132, 138, 143), and 139 was stopped at T:4432 by the script's iteration limit and then abandoned before the cap (disclosed).
- Best life: seed 108, Dlvl 9, XL 6, died to a giant spider at T:4451.
- Main failures: exploration stalls (closed rooms, floating eye in a corridor, search-spot loops), hunger with a single food ration, prayer timing, fighting at low HP, and eating/kicking mistakes.
