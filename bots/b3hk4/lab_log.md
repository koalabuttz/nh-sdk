# b3hk4 lab log

Playtest notes. Each run is numbered R1, R2, ... (every `nhsdk run`).
Tags: INTERFACE (SDK or presentation), GAME (NetHack), SELF (my code or mistake).

## Life 1: seed 101 (Valkyrie, human lawful female)

- R1: `nhsdk start b3hk4 --seed 101`. First probe script answered `n` and printed the role menu. Fine.
- R2: role/race/alignment via `game.select` by text, then "Yes; start game", then "No, just start play". The gender menu did not appear (only one legal answer for this role). The script had no entry for "Yes; start game" and stopped at that menu. SELF, cost 1 run.
- R3: creation finished. Hero Agent, Dlvl 1, HP 16, T1. Started as the tutorial-free game with a little dog.
- R4: first play loop. Travel into a gas cloud raised "Step into that vapor cloud?" (YnNeed). My loop cancelled it, which sent ESC to the travel prompt. SELF, cost 1 run.
- R5: the hero was not drawn on the map (no Fact.HERO, no '@' anywhere). The vapor cloud glyph is '#' and was drawn over the hero's square. My loop cancelled every decision and did nothing for the whole run. INTERFACE (cloud hides the hero), cost 1 run. Fix: at the command prompt `obs.cursor` is the hero's square.
- R6: a play run with the cursor fallback in place of the hero glyph. Stopped at the decision cap with the same no-hero line (my cancel rule made it look stuck). SELF, cost 1 run.
- R7: a read-only debug probe of the cell under the cursor. Cost 1 run.
- R8: with the cursor fallback, the loop explored Dlvl 1 to XL2 (T38 to T266). "That door is closed." came from travel. Travel does not open doors. SELF: my loop had no door step.
- R9: frontier search reported no frontier and "STUCK" at T524 with much of the map unexplored. Cause: my BFS treated every `|` and `-` as wall, but open doors are drawn with those glyphs in a non-gray colour. SELF, cost 1 run (~250 turns of pointless 's' searching, in R8-R9).
- R10: the loop walked into a room with three nymphs. A wood nymph stole the small shield and teleported away. The loop hit it first (it was adjacent and hostile). GAME, mild. The hero ate its only food ration at T737 (Hungry).
- R11: the loop reached Dlvl 3 at T1245 (XL3). Died at T1269: a gas trap put the hero to sleep, then a gnome lord and gnomes with crossbows finished it. The death questions (possessions identified, etc.) were cancelled with ESC, so the tombstone was lost. SELF: must answer `n` to the death questions (learnings/interface.md says so). Gnomes on Dlvl 3 suggest the Gnomish Mines branch from Dlvl 2; my script takes whichever `>` it finds first and has no way to tell the branches apart. GAME + SELF.

Life 1 result: seed 101, died on Dlvl 3, T1269, XL3, cause: gas trap sleep then gnome lord and gnome crossbows. Hunger: ate its only food ration at T737; not the cause.

## Life 2: seed 102 (Valkyrie, human lawful female)

- R12: creation in one run (create.py). Seed 102, Dlvl 1, T1.
- R13: the play loop went down to Dlvl 2 at T340 and killed a locked door (kick, twice). At T399 it prayed at low HP (hp 4 or less): "You feel that Tyr is pleased. You feel much better." That prayer worked. Then the loop died to a newt on Dlvl 2 at T436, XL1, max HP 16. Tombstone: "killed by a newt".
  SELF, the whole life: `monsters()` only counted letters and `@`. A newt is `:`, so the hostile newt next to the hero was never attacked. The loop kept calling travel_to('>') which stopped each time the newt was in view (27 times in a row), while the newt bit it to death. The lab-log lesson: a script must print what it cannot classify, not skip it silently.
  Cost: one life (seed 102 ended at T436, not the depth goal). About 1 run.
- R14: creation for seed 103 (create.py, one run).
- R15: play loop: no frontier and no '>' known at T605 on Dlvl 2. The map was not shown, so I added a screen print on STUCK.
- R16: same level, search fallback. Still no frontier. The unexplored part was behind boulders ('`'). BFS treated boulders as passable; travel refuses to push boulders, so every target behind them failed and got marked visited. SELF, about 2 runs.
- R17: added "reset visited" once per level, then boulder pushing as the step (walk into it). It pushed the same boulder back and forth (about 27 pushes, T1512-1620). SELF.
- R18: capped boulder pushes at 8 per level and treated boulders as walls after that. Prayed for Hungry->Weak at T1634 ("well-pleased", "Your stomach feels content"). XL4. GAME (the Valkyrie's only food ration was eaten at T1219).
- R19-R21: Dlvl 2 wandering. The '>' was seen in a room at T2859 but the loop kept exploring since XL4 < Dlvl+3. SELF (too strict descend rule). Cost about 2 runs. Fixed with LEVEL_STEP_CAP=150.
- R22: Dlvl 3 and Dlvl 4 at T3062 and T3126, XL5.
- R23: died on Dlvl 5 in the Gnomish Mines at T3574, XL5, max HP 49. Tombstone: "killed by a jackal". I was Fainting/Weak with no food. A second prayer at T2644 (not seen in my tail output) made the prayer gap 930 turns at T3574, so no prayer was possible. The hero fainted and the jackals killed it. Hunger involved: YES. Cause: no food carried (SELF: the script never picked up food or ate corpses) and the prayer timing. GAME for the hunger clock, SELF for no food plan. Also the Mines: the descent took the Mines branch from Dlvl 4 (the script has no way to tell the branch apart; GAME+SELF).
  Cost: this life. Maybe 6 runs of food trouble (R19-R23).
- R24 onward: corpse/food-on-floor eating added (`eat_here`, SAFE_FOOD list). Not yet tested.
- R25 (seed 104 creation was R24): found the stale prayer timer. state.json kept seed 103's prayer turn (2644), so a new character could not pray. Fixed: the turn counter going back means a new character. SELF, cost about 1 run (Weak at T2242 with no prayer).
- R25-R29: seed 104 went down to Dlvl 6 by T2563 at XL4 (the level-step cap of 150 pushed it down). Boulder pushes, floor food (a jackal corpse eaten at T1898, tastes terrible, fine). Prayed for Weak at T2242 ("well-pleased").
- R30: died on Dlvl 6 at T2970, XL5, max HP 38. Tombstone: "killed by a giant ant". Hunger was Hungry with no food and the floor-food walk was running ahead of combat. The loop kept travelling to food while the ant bit (the travel prompt shows in the messages between bites). SELF: priority bug (hunger branch before combat). Also the 1000-turn prayer gap blocked an emergency prayer (last prayer T2242, died T2970 at low HP). Cost: one life.
  Changes after this: combat before food; emergency prayer gap 350 (SOS_GAP), hunger prayer also uses the 350 gap for Weak.

## Life 5: seed 105 (Valkyrie, human lawful female)

- R31: creation (create.py), one run.
- R32-R36: Dlvl 1 down at T183 (XL1, the step cap was 150). Raised LEVEL_STEP_CAP to 250. Dlvl 3 had no visible way on: search spots (12 of them, one per 3-square neighbourhood, travel + search 12) and a locked door at (52,2) that took many kicks. SELF/GAME: the level needed the locked door. Cost about 3 runs on Dlvl 3. Changed: kicks up to 10 per door, STUCK resets the search list up to 3 times.
- R36: reached Dlvl 5 at T2051 (XL3, HP 30). Food: ate the ration at T738 (Hungry) and a floor food ration at T1723.
- R37: died on Dlvl 5 at T2284, XL3, max HP 30. Tombstone: "killed by a rothe". The rothe (q, three attacks) took the hero from full to 0 in a few turns; the prayer threshold (HP at 1/7 or 5 or less) was never reached before the death, because one turn of rothe attacks can take 10+ HP. SELF: I dived at XL3 (the step cap pushed it down on every level, and the rule was XL >= Dlvl+3 or explored). GAME: rothes are dangerous for an XL3 character. Cost: one life.
  Changes: LEVEL_STEP_CAP 400, DESCEND_MARGIN 2 (so XL must be Dlvl+2 before the step cap is the only way down).
- R38: seed 106 creation.
- R39-R41: Dlvl 4 was a Gnomish-Mines-looking level (irregular cave). A gnome with a bow took the hero to 20/43 HP at T1035; the loop prayed (T1043, "well-pleased"). The loop then waited ('s') for ranged attackers, which does nothing; added "walk up to a distant hostile" (travel to its square, 12 tries). It worked.
- R42-R43: stuck at the stairs. An anti-magic field ('^') sat in the path to '>'. travel refused the trap; my loop walked by hand, the game asked "Really step onto that anti-magic field?" and the loop cancelled every time (UNHANDLED PROMPT). Fixed: answer y for anti-magic, n for other traps. SELF.
- R44: DESCEND went UP. travel_to('>') reported "arrived" on the '<' I had just arrived on, and I pressed '>' there, which goes up. In NetHack the '>' cursor key also stops on '<' in the position prompt. The loop went from Dlvl 5 up to Dlvl 1 and back down (about 200 turns). SELF plus INTERFACE: travel_to('>') can land on '<'. Fixed: check `here(game)` for "staircase down" before pressing '>'. The SDK's `here` helper worked for this.
- R45-R46: Dlvl 5-6 at XL6. Found a food ration on the floor at T3970 (EAT FLOOR); good.
- R47: died on Dlvl 6 at T4846, XL6, max HP 59. Tombstone: "killed by a housecat". Hunger prayer at T4822 used the emergency prayer window ("well-pleased", "stomach content"). 24 turns later a housecat and a human zombie wore the hero down at low HP with the prayer gap (350) not yet passed. SELF: the hunger prayer and the emergency prayer share one timer, and the loop had no retreat or rest rule (added a rest rule after this death: below 60% HP with no monster in view, search 20). GAME: a feral housecat and human zombie at Dlvl 6 are ordinary.
- R48: seed 107 creation.
- R49-R53: seed 107 went to Dlvl 4 at T1734 (XL3). Boulder pushing again on Dlvl 1 and Dlvl 3 (about 16 pushes, SELF/GAME: boulders block corridors on this map). Found food on the floor and ate it at T1543.
- R53: died on Dlvl 4 at T2168, XL3, max HP 29. Tombstone: "killed by a cave spider". The death message list shows ten "The cave spider bites!" in a row with no "You hit" in the last lines, so my loop was not attacking. Cause not yet known. Added a trace: every HP drop of 3 or more is printed with the label of the last decision, so the next death shows what the loop was doing.
- R54: seed 108 creation. R55-R57: seed 108 reached Dlvl 5 at T1001 (XL3), then Dlvl 6 at T1318 (XL4). Died on Dlvl 6 at T1436, XL4, max HP 40. Tombstone: "killed by a newt". Ten "The newt bites!" in a row and no "You hit". Cause not seen at the time; see seed 109, which showed the same pattern.
- R58: seed 109 creation.
- R59-R61: traced adjacent monsters. The look text is the monster's name, e.g. "a lizard (newt)"; "peaceful" appears only for peaceful ones (an `@` Carignan). The trace printed "label" from the previous decision (a display bug in my trace, not in the loop).
  The trace found the cause: the loop attacked a floating eye (`e`, blue). "You are frozen by the floating eye's gaze!" The hero then cannot act, and the grid bugs and newts bite for many turns. SELF: I never excluded `e` from melee. Probably the cause of the seed 108 newt death and maybe the seed 107 cave spider death (not checked; the trace was not yet there).
- R62: seed 109 died on Dlvl 5 at T1893, XL4, max HP 48. Tombstone: "killed by a grid bug". Paralysed by a floating eye (see above). Fix: the loop never melees `e` now.
- R63-R70 (seed 110): creation, then Dlvl 2 at T492, Dlvl 3 at T791. Dlvl 3 hid its '>' behind a level I could not finish: STUCK three times, search spots found nothing. A trap door at T2745 dropped the hero to Dlvl 6 at 22/45 HP. A rabid rat and an imp; the hunger prayer at T2444 had used the emergency window (389 turns before the next one), so the HP-5 prayer at T2833 failed ("The imp hits! ... You die"). Tombstone: "killed by an imp". Hunger involved: YES (a hunger prayer ate the emergency prayer). Cost: one life, plus about 4 runs of stuck exploring on Dlvl 3.

## Summary of the playtest (runs 1-70)

| Life | Seed | How it ended | Deepest | Turn | Hunger |
|---|---|---|---|---|---|
| 1 | 101 | killed by gnome lord and crossbows after a gas trap put it to sleep (Dlvl 3, Mines-like) | 3 | 1269 | no |
| 2 | 102 | killed by a newt; `:` not treated as a monster (SELF) | 2 | 436 | no |
| 3 | 103 | killed by a jackal while fainted from hunger, in the Gnomish Mines | 5 | 3574 | yes |
| 4 | 104 | killed by a giant ant; food walk ran ahead of combat (SELF) | 6 | 2970 | partly |
| 5 | 105 | killed by a rothe at XL3, dived too early | 5 | 2284 | no |
| 6 | 106 | killed by a housecat and a human zombie; hunger prayer used the emergency window | 6 | 4846 | yes |
| 7 | 107 | killed by a cave spider, ten bites with no attack logged (probably a floating eye, not verified) | 4 | 2168 | no |
| 8 | 108 | killed by a newt, ten bites with no attack logged (probably a floating eye, not verified) | 6 | 1436 | no |
| 9 | 109 | killed by a grid bug while paralysed by a floating eye (attacked by my loop) | 5 | 1893 | no |
| 10 | 110 | killed by an imp after a trap door to Dlvl 6; prayer at HP 5 failed (hunger prayer 389 turns earlier) | 6 | 2835 | yes |

Hunger was involved in lives 3, 6 and 10, and partly in 4. Every life was lost; none reached Dlvl 7.
