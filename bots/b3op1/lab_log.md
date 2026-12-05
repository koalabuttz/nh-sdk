# b3op1 lab log

Playtest: human lawful female Valkyrie, seeds 101, 102, ... in order.
Time-sink tags: INTERFACE / GAME / SELF.

## Life 1 — seed 101

- R1 create.py: character creation by menu text. Gender menu skipped (Valkyrie is female only). Worked first try; select-by-text saved time.
- R2 probe.py: dumped cells+colors and inventory. Starting kit: +1 spear (not long sword in this version), +0 dagger, +3 small shield, food ration. Doorways without doors show as '.'.
- Wrote lib.py: own Dijkstra explorer (frontier = unvisited walkable cell next to blank), F-direction melee with farlook peaceful check, eat when Hungry, pray when HP<1/7 or Weak (gap 1000 turns), Elbereth when low, descend when level explored. Avoid mines stairs (here() text).
- R3 play.py: 500 idle actions -> RunawayLoop. After `F`, the need is a *command* KeyNeed, not a direction; my code waited for kind=="direction" so never sent the direction. SELF, 1 run. Added my own idle-loop guard.
- R4: ran 400 iters; "Step into that vapor cloud?" prompt (from a destroyed fog cloud) cancelled over and over. GAME (didn't know the prompt), cheap. Answer y for vapor, n for other clouds.
- R5/R6: script stopped with "no hero": while standing in a vapor cloud `obs.hero` is None (no HERO fact), though `obs.cursor` is on the hero. INTERFACE, 2 runs (one was a mypy failure in a probe, SELF). Fallback hero = cursor.
- R7: DIED. Seed 101: killed by a wand (gnome's wand of striking) in the Gnomish Mines Dlvl 3, T915, XL4. Deepest Dlvl 3. No hunger issue.
  - Cause: my mines check used `here()` text, but it only says "There is a staircase down here." — no branch name. SELF (wrong assumption), cost the life. Then gnome lord archers + gnomes with darts + wand; I engraved Elbereth and *searched* under ranged fire at <1/2 HP. SELF.
  - Fix: after each descent check ^O overview; if in the Mines go back up and mark those stairs. Drop Elbereth-and-rest when hostiles are at range.

## Life 2 — seed 102
- R8 create (seed 102). R9 play: D2 reached T268, then stuck until T2502: a locked door; my kick loop stopped after the first kick because the message is "Whammm!!" and I matched "WHAMM" case-sensitively. SELF, ~2200 turns + 1 run. Hunger: ate the ration, prayed when Weak (well-pleased, fixed).
- R10: still oscillating for 2500 turns at the same door ("Thwack!!" also ends my kick loop). SELF ~2500 turns, 1 run. Added a per-iteration decision log to runlog.txt.
- R11 (30 iters debug): door was open by then, found '>'.
- R12: D3. Stopped "nothing to do": a gas spore (gray e) I refuse to path through sat in the only corridor to '>'. SELF. Now melee gas spores when HP>=26 and wait when the stairs are unreachable.
- R13: ^O overview check worked: went down to D4, saw Mines, came back up, found main '>'. Then DIED. Seed 102: killed by a rothe, Dlvl 4, T9711, XL6 (HPmax 54). Deepest Dlvl 4 (main), also visited Mines 4. Hunger: yes, chronic — prayed 4 times for Weak; ate corpses, 3x "Rotten food" (blinded, passed out). Death cause: fought on at low HP because prayer gap (590) was <1000 and my Elbereth rule needed 2+ adjacent at <1/4 HP. SELF.
  - Also: my farlook peaceful check flagged lichens/gnomes as peaceful (printed text did not say peaceful) — investigating. SELF/INTERFACE?
  - Turn burn: 9700 turns for 4 levels (full exploration + searching). Descend sooner.

## Life 3 — seed 103
- R14 create (seed 103). R15 play: 5700 turns on Dlvl 1 with '>' in view. My stuck rule (30 failed steps -> mark goal bad) marked the *stairs* bad after getting caught in a web ('"') next to them. SELF, ~4000 turns, 1 run. Debug probes R16, R17 (SELF). Fix: webs cost like traps; never mark the stairs bad; fall back to travel_to('>').
- R18: D3. R19: D4: main '>' not found in 1500 turns; my "take the Mines" fallback looped (scan() re-filtered the stairs I had just chosen) -> idle stop. SELF, 1 run. Also a water nymph I attacked *while asleep* stole my +3 shield: AC 6 -> 10. GAME/SELF.
- R20: kicks on "Thwack!!" fixed (that message is also a failed kick). Found main stairs, D5 Oracle, D6.
  Idle stop: in this version `s` next to a seen monster takes NO time ("You already found a monster. Use 'm' prefix to force another search."). GAME rule I didn't know; cost 1 run. Rest on Elbereth with `m` `s`.
- R21: DIED. Seed 103: killed by a wolf (summoned by a werewolf), Dlvl 6, T10220, XL7, AC10. Deepest Dlvl 6. Hunger: prayed ~8 times for Weak over the life; it used the prayer that might have saved me (prayed for HP at T10171, died T10220). Also Woodland-elf/werewolf '@' ignore Elbereth.
  - Fixes for next life: pick up + wear armor found (body armor, helm, shield), never attack a sleeping nymph.

## Life 4 — seed 104
- R22 create (seed 104). R23 play: D3 main stairs not found in 1500 turns -> took the Mines (fallback now works). Mines D4: werejackal bite -> lycanthropy; prayer cured it ("You feel purified") but I was in jackal form when I tried to engrave ("You can't even hold anything!"), then my script *rested on a failed Elbereth* while a rothe hit 3x/turn. DIED. Seed 104: killed by a rothe, Gnomish Mines Dlvl 4, T2652, XL5. Deepest Dlvl 4. Hunger not involved (ate 2 rations + corpses). SELF (rest rule trusted Elbereth without checking), GAME (lycanthropy).
  - Fix: on Elbereth, any HP loss with a hostile adjacent -> stop resting and fight.

## Life 5 — seed 105
- R24 create (seed 105). R25: stopped "nothing to do" at T941 on D1 although frontier existed (transient: blocked/bad sets); probe R26 showed it. SELF. Now retries with search instead of stopping.
- R27: Wore an orcish helm (armor pickup worked, AC5). D4 by T3400. Then: werejackal bite (lycanthropy), I ate a coyote while infected -> "You cannibal!" (Luck penalty), prayer at T4736 "displeased" (bad Luck), lots of misses. DIED in a shop on D4: seed 105, killed by a grid bug (!) after a gnome lady's axe, T5403, XL5. Deepest Dlvl 4. Hunger involved only indirectly (cannibal corpse). GAME rule I didn't know (canines are cannibalism for a werejackal), SELF (no lycanthropy handling).
  - Fix: track "You feel feverish" -> pray to cure as soon as the gap allows; no canine corpses while infected; no eating while polymorphed.

## Life 6 — seed 106
- R28 create (seed 106). R29: 3700 turns on D3: search-target choice flip-flopped between two squares (the choice depended on where the hero stood), 2000+ turns of walking back and forth. SELF. Fix: commit to one search goal until done.
- R30: stopped "nothing to do": I was in a one-square dead-end corridor north of a room, and a floating eye had parked in the broken door, the only way out. `s` next to it took no time, so my waits were no-ops. GAME+SELF.
- R31: threw my dagger at it (hit, not dead). Dagger filter had excluded "(alternate weapon; not wielded)" because it contains "wielded". SELF.
- R32: fallback threw the spear too (hit, still alive) -> unarmed. SELF (bad idea).
- R33: wait script used screen columns as map x (screen() has a 3-char row label prefix; I read x off the ruler). INTERFACE-ish/SELF, 1 run. Use obs.find instead.
- R34: waited 400 turns with `m` `s`; the eye never moved (speed 1).
- R35: punched it bare-handed, reasoning nothing else could reach me while paralysed. Paralysed repeatedly and STARVED. Seed 106: died of starvation, Dlvl 3, T5562, XL3. Deepest Dlvl 3. Hunger: yes, the cause. SELF: I didn't check hunger/prayer timing before gambling on paralysis.
- R36 finish.py: answered the death questions.
  - Lesson: a floating eye in a doorway is a run-ender with this kit; keep the spear, throw only spare daggers; don't explore one-square dead ends next to doorways while an eye is near.

## Life 7 — seed 107
- R37 create (seed 107). R38 play: fast start (D5 by T1707, 4 food rations found). D6 at XL5. Hill orc pack: I engraved Elbereth at <40% HP with 3 orcs adjacent and died during/after the engrave turn. DIED. Seed 107: killed by a hill orc, Dlvl 6, T4759, XL5 (HPmax 60). Deepest Dlvl 6. Hunger not involved (ate rations). Prayer was available but HP never sat in the 1/7 window (dropped from ~20 to 0 in one turn). SELF (too deep for XL, Elbereth too late).
  - Fix: Elbereth at <60% when 2+ adjacent; on Dlvl>=4 don't descend while XL < depth (unless 2000 turns on level).

## Life 8 — seed 108
- R39 create (seed 108). R40 play: D4 by T3148. Prayed for Weak at a gap of 883 turns -> "Thou art arrogant, mortal" (lost a level); later fainted from hunger next to a paper golem. DIED. Seed 108: killed by a paper golem while Fainting, Dlvl 4, T3482, XL5. Deepest Dlvl 4. Hunger: yes, the main cause. SELF (prayer gap rule 800 too short; prayer timeout after a success is rnz(350) and can be large) + GAME (food scarcity).
  - Fix: Weak prayer only at gap>1000 (Fainting >700); eat any fresh own-kill corpse not on a blacklist (cockatrice, were*, human, pets, zombies/mummies, kobolds, nymphs...).

## Life 9 — seed 109
- R41 create (seed 109). R42 play: D4 main '>' not found in 1500 turns -> Mines. Mines D5, D6 at XL6. Hill orc pack again; prayer gap 746 (not available). DIED. Seed 109: killed by a hill orc, Gnomish Mines Dlvl 6, T4183, XL6. Deepest Dlvl 6. Hunger: prayed once for Weak (T3437) which then left no prayer for HP. GAME (orc packs) + SELF (weak tactics).
  - Fix: flee up '<' if HP<35% with hostiles adjacent and the up stairs within 3 steps; search spots scored by unexplored area behind the wall.

## Life 10 — seed 110
- R43 create (seed 110). R44: 3700 turns on D1 looking for '>' (found after long searching). R45: D3 by T4332; stopped "nothing to do": AGAIN a floating eye outside the doorway I stood in, the only way on (no diagonal moves out of a doorway). Threw dagger + gem, did not kill it.
- R46: my new "wait for the eye to move" loop waited ~9000 turns (T5551-T14900): the eye never left. Prayed for food 5+ times. Finally a horde (cave spider, geckos, large kobold, wererat) caught me low. DIED. Seed 110: killed by a large kobold, Dlvl 3, T14960, XL5. Deepest Dlvl 3. Hunger: yes, chronic during the wait. SELF (waiting forever was wrong), GAME (floating eye in a chokepoint).
  - Fix: last resort, after 3 wait cycles with full HP, not hungry, no other hostiles in view: melee the eye.

## Life 11 — seed 111
- R47 create (seed 111). R48 play: fast descent (D3 by T895), Mines check bounced me back from D4. A giant bat: I missed it 6 times in a row, prayed at low HP (worked, T1278), kept missing, Elbereth, the erratic bat kept biting while my rest-on-Elbereth rule only reacts to *adjacent* hostiles at decision time. DIED. Seed 111: killed by a giant bat, Dlvl 3 (Mines 4 briefly), T1318, XL3. Deepest Dlvl 4 (Mines, bounced). Hunger not involved. GAME (bad luck) + SELF (rest rule vs erratic flyers).
  - Fix: on Elbereth, any HP loss at all -> stop resting.

## Life 12 — seed 112
- R49 create (seed 112). R50 play: D4 at T989 with XL3 (too fast). Ate a yellow mold corpse -> poisoned and hallucinating. Werejackal bite (lycanthropy) at T1704, prayer used at T1462 for hunger. Jackal pack + homunculus. DIED. Seed 112: killed by a fox, Dlvl 4, T1766, XL4. Deepest Dlvl 4. Hunger: prayer spent on Weak at T1462 left none for the fight. SELF (descent pace, mold corpses allowed by my blacklist).
  - Fix: descend only when XL > depth (or 1500 turns on the level); blacklist molds/lizard(no: fine)/beetles/homunculus.

## Life 13 — seed 113
- R51 create (seed 113). R52 play: good start: found my lost-kind +3 small shield again? (picked up "uncursed +3 small shield" on D4 - wore it, AC back), D6 by T1934 at XL~6. Prayer for Weak at T1811 worked; at T2806 (gap 995) "displeased" (timeout still high). Then fainting repeatedly; an ape killed me while fainted. DIED. Seed 113: killed by an ape while Fainting, Dlvl 6, T3080, XL6. Deepest Dlvl 6. Hunger: yes, the cause. GAME (no food found on D5-6; prayer timeout luck) + SELF (no food strategy beyond corpses of my kills).
  - Fix: when out of food and hungry, go down (new level = new monsters = corpses).

## Life 14 — seed 114
- R53 create (seed 114). R54 play: D3 by T907, fell through a trap door to D5 at XL4 (T1360). Bugbear, kobold lord darts, gnome king, pony. Elbereth worked (pony fled twice), but a fleeing pony still kicked; my rule then attacked (erasing Elbereth), missed, died. DIED. Seed 114: killed by a pony, Dlvl 5, T1536, XL4. Deepest Dlvl 5. Hunger not involved. Prayer unused (HP never inside the 1/7 window before the killing turn). GAME (trap door) + SELF.
  - Change: rest to 80% HP before exploring on.

## Life 15 — seed 115
- R55 create (seed 115). R56 play: steady: D4 by T1982 at XL5, AC5 (orcish helm). D4 had no '>' found after 3100 turns and 361 searched squares -> "nothing to do". SELF (search heuristics) / GAME (hidden stairs).
- R57: added a second search pass. Killed a floating eye with thrown daggers (worked this time). Then my corpse-eating walked into a shop and ate the shop's bat corpses ("You bite that, you pay for it!") with $0; the shopkeeper turned hostile and zapped a wand of striking. DIED. Seed 115: killed by the shopkeeper, Dlvl 4, T5759, XL6. Deepest Dlvl 4. Hunger: indirectly (I was eating because hungry). SELF (no shop awareness).
  - Fix: no corpse eating with an '@' within 10 squares; never pick up "unpaid" items.

## Life 16 — seed 116
- R58 create (seed 116). R59 play: 11,000 turns on Dlvl 1 (!). R60 probe: the frontier *was* reachable; my `blocked` edge set (a step that failed once, e.g. pet in the way) never expired within a run, so the only doorway out stayed "blocked" and the explorer searched walls forever. SELF, ~10,000 turns and 1 run (survived thanks to 6 successful hunger prayers). Fix: blocked edges expire after 40 turns; bad cells cleared every 300 iterations.
- R61: fixed explorer flew: D2..D6 in 1200 turns, killed 2 floating eyes with thrown daggers, found leather armor (AC3). Mines bounce at D5 worked. On D6 a mixed horde (bugbears, gnome lady, kobold lady/lord/shaman, gnome) surrounded me; Elbereth hit, prayer for HP worked at T13392 (full HP 63), still died 10 turns later. DIED. Seed 116: killed by a kobold lady, Dlvl 6, T13402, XL6. Deepest Dlvl 6. Hunger: chronic on D1 (prayers), not at death. Also cancelled "There are 2 food rations here; eat one?" — my eat code only knew corpse prompts. SELF.
  - Fix: answer y to floor non-corpse food when no '@' (shopkeeper) is in view.

## Life 17 — seed 117
- R62 create (seed 117). R63 play: D6 by T2502 at XL~5 (found corroded banded mail on D4 and wore it). My "out of food -> go down" rule overrode the XL gate, so I arrived on D6 underleveled. Elbereth repeatedly, prayer for HP at T3575 worked, then gnome lord/kobold group again. DIED. Seed 117: killed by a kobold lady, Dlvl 6, T3952, XL5. Deepest Dlvl 6. Hunger: it drove the early descent. SELF.
  - Fix: the hunger descent also needs XL >= depth.

## Life 18 — seed 118
- R64 create (seed 118). R65 play (4000 iters, alive): D6 by T3816, D7 at T5087 — new deepest. XL7, AC1 (picked up and wore armor on the way), HP 78. Two HP prayers worked (T3900 was hunger, T4966 HP). Elbereth + fight loop held against wolves/bugbears. Lizard corpse eaten (petrification resistance while it lasted).
- R66 play: D8 at T5451 (deepest of the playtest). Out of food again (only corpses). A baluchitherium (2x 5d4) on D8: Elbereth engraved, hit through it at HP 21/78, prayer not available (last T4966). DIED. Seed 118: killed by a baluchitherium, Dlvl 8, T5675, XL7. Deepest Dlvl 8. Hunger: the "no food -> descend" rule took me from D7 to D8 quickly; not the direct cause. GAME (out-of-depth heavy hitter) + SELF (no escape items/tactic).

## Life 19 — seed 119
- R67 create (seed 119). R68 play: D3; ended up in a corridor *between two floating eyes* (one each side), stairs known beyond. Threw both daggers (alive). My last-resort melee only triggers in the "nothing to do" branch, not in the "stairs known but unreachable" branch, so it waited ~1000 turns. SELF.
- R69 kill_eye2.py: meleed the east eye: paralysed twice (~265 turns total, Hungry -> Fainting), killed it ("You feel agile!"). Nothing could reach me in the corridor, so it was survivable this time.
- R70 play: prayer fixed Fainting (T4317). A cave spider hid under the eye corpse; then caught in a spider web (to-hit penalty while trapped), missed a giant rat 6 times, grid bug + newt + rats finished me at 4 HP. DIED. Seed 119: killed by a grid bug, Dlvl 3, T4363, XL4. Deepest Dlvl 3. Hunger: yes (Fainting from the eye paralysis), fixed by prayer just before; the prayer then wasn't available for HP. GAME + SELF.

## Life 20 — seed 120
- R71 create (seed 120). R72 play: D6 by T2413 (trap door D5->D6) at XL~5. Picked up 2 pancakes but my eat step is after the fight/Elbereth steps, so with hostiles around I never ate them; prayed while Fainting at gap 939 -> "Thou art arrogant" (lost a level). DIED. Seed 120: killed by a giant ant while Fainting, Dlvl 6, T3696, XL5. Deepest Dlvl 6. Hunger: yes. SELF (eat priority, prayer gap rule) + GAME (prayer timeout).

## Summary (stopped after 72 runs)

Bug report filed: obs.hero None inside a vapor cloud.

Time sinks, by tag:
- SELF: explorer bugs (case-sensitive kick match, search-target flip-flop, stairs marked bad, never-expiring blocked edges) cost ~25,000 game turns and ~8 runs across lives 2, 3, 6, 16.
- GAME/SELF: floating eyes parked in a chokepoint (lives 6, 10, 19): ~11,000 turns, ~6 runs, two deaths. Facts learnt: no diagonal moves out of a doorway; `s` next to a seen monster takes no time ("Use 'm' prefix"); eyes barely move.
- GAME: hunger. 11 of 20 lives prayed for Weak at least once; 5 deaths had hunger as the cause or a direct factor. Prayer timeout after a success is random (rnz 350): prayed at gaps of 883, 939, 995 and was refused/smitten.
- SELF/GAME: packs (hill orcs, kobolds, gnomes + bugbears) at Dlvl 5-6 at XL5-6 killed 6 lives. Elbereth is not respected by @ (elves, were@), and fleeing monsters still hit.
- GAME: lycanthropy (werejackal) twice, with "You cannibal!" from a coyote while infected.
- INTERFACE: obs.hero None in a vapor cloud (2 runs); reading x coordinates off the screen() ruler (it has a 3-char row prefix) cost 1 run.

SDK features: select-by-text made character creation a 1-run job every life. game.last/game.since(mark).text and game.log made every death diagnosable from my runlog. look() was the peaceful check (reliable). travel_to('>') was a good fallback when my own pathing failed. settle() used everywhere. count('s', n) is silently a no-op next to a seen monster (game rule), which my loops misread as waiting.

Correction: life 1 actually used 8 runs (create, probe, play x3, probe2 mypy-fail, probe2, play), not 7, so my R-numbers from R8 on are one low. True total: 73 `nhsdk run` invocations.
