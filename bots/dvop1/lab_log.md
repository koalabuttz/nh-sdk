# dvop1 lab log

Goal: deepest Dlvl per life, seeds 101.., 5,000-turn cap, human lawful female Valkyrie.

## Life 1: seed 101

- Run 1-2: create.py. SELF: first version matched "Valkyrie" in the menu header
  (race menu header names the role) -> ChoiceError. Fixed by matching selectable rows only. (1 run, 0 turns)
- Run 3: dive.py v1 (frontier BFS, step by step, F-attack adjacent hostiles after farlook,
  eat ration when Hungry, pray at low HP / Weak). Stuck on Dlvl 1 for 1,100 turns.
  SELF: blocked-move edges were permanent (peaceful hobbits in a doorway blocked the only way),
  and search mode spent 15 turns per spot. (1 run, ~1,000 turns)
- Run 4: blocked edges expire after 40 turns, boulders allowed as last resort.
  Dlvl 1 -> 4 in 400 turns. Ended up in the Gnomish Mines (Dlvl 3 had peaceful dwarves, Dlvl 4 is mines).
  GAME: moving into a closed door opens it with no movement; my code marked that as a blocked edge. Fixed.
  Ate the only food ration at T~700 (Hungry); Hungry again at T1500 with no food.
- Run 5: died. Prayed at T1522 while only Hungry ("well-pleased" but hunger NOT fixed),
  then went Weak ~T1600 with the prayer on cooldown, fainted mid-fight, killed by a hobgoblin.
  GAME (checked src/pray.c pleased()): out of an altar, with Luck 0 and record >= STRIDENT the
  god's action is 1..2, which fixes only MAJOR trouble; Hungry is minor (TROUBLE_HUNGRY < 0).
  Pray at Weak, never at Hungry. Cost: the life (1 run, ~250 turns).
- **Life 1 result: seed 101, killed by a hobgoblin (fainted from hunger), Dlvl 4 (Gnomish Mines), T1764.**

## Life 2: seed 102

- Run 6: create. Run 7-8: dive v2 (pray only at Weak, nutrition estimate, eat fresh safe
  corpses of own kills when est < 700, pick up food, ^O overview to detect the Mines and go
  back up, wall-embedded '.' treated as a doorway for diagonal rules).
- Dlvl 1->4 in 206 turns, then STUCK on Dlvl 4 from T206 to ~T3200 (3,000 turns!) in search mode.
  SELF: the search heuristic counted rock in a 7x7 window, so it searched random spots;
  I also never asked the game for '>' under objects (travel_to finds stairs under items; the
  map shows the item). Unknown which one it was: I did not snapshot the map. (2 runs, ~3,000 turns)
- Then Dlvl 5,6,7 in 270 turns. Died on Dlvl 7 at T3595 meleeing a gold golem to death; the
  prayer had been spent on hunger at T2749. SELF: no escape when HP low and prayer on cooldown.
- **Life 2 result: seed 102, killed by a gold golem, Dlvl 7, T3595, hunger: prayer used for Weak.**

## Life 3: seed 103

- Run 9 create, runs 10-11 dive v3 (Elbereth when HP < 40% with a hostile adjacent, ask the
  game for '>' under objects, map snapshot when search mode starts).
- Run 10: stuck 1,200 turns on Dlvl 3 at one dead-end corridor without ever searching.
  SELF: the search target flipped between two squares each turn (the hero's own '@' was not
  counted as passable, so the square it left looked like a dead end). Fixed with a sticky target.
- Run 11: Mines detection worked (Dlvl 4 '>' led to the Mines Dlvl 5, went back up). Then the
  main '>' on Dlvl 4 was SEEN (lit room) but travel said no_progress: two floating eyes sat in
  the corridor, I never attack 'e', and on no_progress I fell back to exploring instead of
  pathing myself. Search mode ran until the cap. SELF. (1 run, ~3,200 turns)
- **Life 3 result: seed 103, turn cap (T5008), deepest Dlvl 5 (one step into the Mines), hunger: Fainting at the end, 2 prayers for Weak.**
- Decision: stop avoiding the Mines. Mines levels have no secret doors/corridors, and all my
  lost turns so far were hidden-passage searching. Mines' End is around Dlvl 10-13.

## Life 4: seed 104

- Runs 12-13. Took the Mines branch on Dlvl 3. Prayed at T708 for low HP (worked).
  Died T755 on Dlvl 4 (Mines): resting by searching with HP 5/33 while a gnome lord shot
  crossbow bolts from range; Elbereth made melee gnomes flee but not the archer.
  SELF: rest logic ignored ranged attackers. (1 run, the life)
- **Life 4 result: seed 104, killed by a crossbow bolt, Dlvl 4, T755, no hunger.**
- Fix: below 45% HP, travel to '<', go up, rest on the upper level's '>' until 80%, come back
  down. Chase hostiles within 4 squares when healthy (farlook first, cached per turn).

## Life 5: seed 105

- Runs 14-17. Run 15-16: RunawayLoop (500 no-time actions) on Dlvl 1: hero in a doorway, newt
  diagonal to it; `F`+diagonal out of a doorway is refused silently. My is_door() looked at the
  cell char, which is '@' under the hero, so the diagonal rule did not apply. SELF (2 runs, 0 turns).
  Fixed: skip diagonal door attacks, mark a no-time attack as "skip this turn", and a generic
  idle breaker (40 loops without the clock moving -> `ms`).
- Run 17: Dlvl 1->8 in 1,141 turns (Dlvl 4-8 in ~200 turns). Died on arrival at Dlvl 8 at XL2,
  HP 25 max, to a pony: at low HP it tried travel_to('<') with the pony adjacent; each try spent
  a turn ("staircase up" / "The pony kicks!") and never moved. SELF.
- **Life 5 result: seed 105, killed by a pony, Dlvl 8, T1153, no hunger.**
- Fix: retreat upstairs only with no hostile adjacent; on Elbereth, fight back if HP keeps dropping.

## Life 6: seed 106

- Runs 18-20. Dlvl 5 by T615. Dlvl 5 then took ~1,000 turns: GAME: a web sat in a doorway and
  the game asks "Really step into that web?"; I answered n and re-planned the same step every
  40 turns. Webs show as '"' (my ITEM_CHARS!) or hide under the doorway. Then I switched to
  answering y and made '^' passable unless the farlooked trap type is dangerous.
- Died T1668 on Dlvl 6, just arrived with full HP 42: giant bat + dingo while stuck in a web
  (to-hit penalty, cannot leave). HP fell from >=6 to 0 in one turn, so the prayer (legal only
  at HP < 1/7 or <= 5) never triggered. SELF/GAME. (1 run, the life)
- **Life 6 result: seed 106, killed by a dingo, Dlvl 6, T1668, no hunger.**
- Fix: webs avoided except in search mode; Elbereth at 70% HP when 2+ hostiles adjacent; rest
  on my own Elbereth square; rest on '>' to 80% HP before descending (while T < 4,200).

## Life 7: seed 107

- Runs 21-22. Stairs were close: Dlvl 5 by T211 at XL1 / 16 HP. Prayed at T218, then a
  werejackal (@ form ignores Elbereth) + jackals killed it at T255. SELF: diving at XL1.
- **Life 7 result: seed 107, killed by a werejackal, Dlvl 5, T255, no hunger.**
- Every death so far left most of the 5,000 turns unused. Fix: depth gate. Only go below
  XL+3 (plus 1 more per 250 turns after T2500, so the last ~1,000 turns are a pure dive);
  at the gate, finish exploring the level, then camp on '>' searching (monsters come to me).

## Life 8: seed 108

- Runs 23-24. Dlvl 7 by T825 (XL4, gate allowed it). Dlvl 7 needed search mode (~400 turns).
  Died T1543 on Dlvl 6 after retreating up: the hill orc followed me up the stairs. Before
  that my "fight back if HP keeps dropping" rule attacked from the Elbereth square, which
  erases the engraving (3.7 rule), so I re-engraved and attacked in a loop. SELF.
- **Life 8 result: seed 108, killed by a hill orc, Dlvl 7, T1543, no hunger.**
- Fix: on Elbereth only attack monsters that ignore it (@, H, &); rest on my Elbereth square
  rather than walking to '<'.

## Life 9: seed 109

- Runs 25-26. Gate kept it on Dlvl 3-4 at XL1. Ate a gecko corpse -> "Blecch! Rotten food!
  Everything suddenly goes dark." Blind, a shopkeeper next to me showed as 'I' and my code
  attacked the 'I'. The shopkeeper killed me with a wand at T985. SELF (the life).
  Also ~400 turns re-trying one silent diagonal move every 40 turns. SELF.
- **Life 9 result: seed 109, killed by a wand (angry shopkeeper), Dlvl 4, T985, no hunger.**
- Fix: attack 'I' only if I lost HP since the last loop; corpses only within 30 turns, only
  >= 50 nutrition, only when est. nutrition < 450; silent diagonal blocks remembered 2,000 turns.

## Life 10: seed 110

- Runs 27-31. Dlvl 3 needed ~700 turns of search mode. Dlvl 5 by T1320, 6 by T2058.
  Run 29 printed the explore target each 100 actions (debug). Run 30: probe.py farlooked the
  'C's in a room: statues (Fact.STATUE works, played). An idle loop in a doorway: my is_door()
  missed the doorway under '@' (fixed: wall-pattern check also for '@').
- Died T2234 on Dlvl 6 to a human zombie (+ orc zombie): fought from 52% HP down to 0; prayer
  was 620 turns after the last one, my rule wanted 1,000. SELF.
- **Life 10 result: seed 110, killed by a human zombie, Dlvl 6, T2234, hunger: prayed once for Weak (T1611).**
- GAME (src/pray.c): praying too soon costs Luck -3 and god anger, but with HP < 1/7 death is
  the alternative, so now: low-HP prayer allowed 300+ turns after the last one.
- Fix: "healing" hysteresis: below 50% HP, engrave Elbereth and rest on it until 85%.
  Gate tightened to XL+2 (+1 per 300 turns after T2500). Retreat-upstairs disabled (followers).

## Life 11: seed 111

- Runs 32-33. Dlvl 5 at T656, XL3. Killed at T815 by a ROCK MOLE: I stood on Elbereth
  re-engraving and searching while it "turned to flee" and kept biting (a fleeing monster that
  stays adjacent still attacks). SELF (the life).
- **Life 11 result: seed 111, killed by a rock mole, Dlvl 5, T815, no hunger.**
- Fix: with a hostile adjacent, always fight (pray first at HP < 1/7). Elbereth only to rest
  when nothing is adjacent.

## Life 12: seed 112

- Runs 34-36. Dlvl 3 had two '>' (main + Mines branch). I always took the first one in screen
  order; it had no known path and a mold sat in the other route's doorway, which my BFS
  treated as a wall. Stuck T344-T2059 (1,700 turns). SELF.
  Fix: sort '>' by (recently failed, reachable by my BFS, distance); farlook every 'F' once
  and treat lichen / brown mold (Valkyries resist cold) / yellow mold / violet fungus /
  shrieker as attackable and passable.
- After the fix: Dlvl 3 -> 10 between T2059 and T3578 (about 215 turns per level).
- Died T3836 on Dlvl 10 (XL6, 57 HP): fainted from hunger next to an ogre. Last prayer T3585
  went to low HP (owlbear), then Weak at ~T3700 with no food. GAME/SELF.
- **Life 12 result: seed 112, killed by an ogre (while Fainted), Dlvl 10, T3836, hunger: yes.**
- Fix: detour to any '%' within 12 steps when est. nutrition < 800 (pick up real food);
  when Weak and no food, eat any own kill up to 45 turns old; when Fainting, pray if 300+ turns.

## Life 13: seed 113

- Runs 37-38. Gate camping on '>' at Dlvl 3 and 4 cost ~1,000 turns for 2 XLs (monster
  generation is slow). Died T1759 on Dlvl 5 (XL3, 32 HP) to a rothe (3 attacks/turn), 4 misses
  in a row; prayer had been spent on hunger at T1622. SELF (camping was a poor trade).
- **Life 13 result: seed 113, killed by a rothe, Dlvl 5, T1759, hunger: prayed for Weak at T1622.**
- Change: no camping. Gate now only means "explore the whole level before descending" while
  depth+1 > XL+2.

## Life 14: seed 114

- Runs 39-40. Dlvl 5 at T636 (XL3). Walked into a crowded room (gnome king, gnome lady with a
  crossbow, bugbear, hobgoblin, kobolds, jackal). Died T684, 37 max HP to 0 within a few turns,
  never under 1/7 at the start of a turn so no prayer.
- **Life 14 result: seed 114, killed by a gnome king, Dlvl 5, T684, no hunger.**
- GAME (src/monmove.c dochug/distfleeck, onscary): a monster scared by Elbereth does not melee
  you, unless it cannot move away (MMOVE_NOMOVES -> panicattk). So Elbereth works in open rooms
  and fails in corridors - that explains the rock mole (life 11). @ humans, minotaurs,
  shopkeepers, blind or peaceful monsters ignore it. Fighting from the square erases it (uhitm.c u_wipe_engr(3)).
- Change: Elbereth when HP < 40%, prayer not available, standing with 6+ open neighbours; fight
  back if still hurt.

## Life 15: seed 115

- Runs 41-42. Fell through a HOLE on Dlvl 4 (trap targeting works: "to trap" then Dlvl 6 at
  T844), which was the Mines (Orcish Town variant of Minetown, full of Uruk-hai and hill orcs).
  The food detour tried to walk into a shop past the shopkeeper. Died T1306 at XL6 resting on
  Elbereth while a hill orc and an Uruk-hai hit me diagonally from a doorway: my
  adjacent_hostiles() skipped diagonal neighbours when either square looked like a doorway,
  but broken/doorless doorways allow diagonal attacks. SELF.
- **Life 15 result: seed 115, killed by an Uruk-hai, Dlvl 6 (Mines), T1306, no hunger.**
- Fix: no doorway filter for attacks (a refused attack takes no time and is skipped for that
  turn); never pick up items that are for sale.

## Life 16: seed 116

- Runs 43-44. Dlvl 6 at T859 (XL3). At T1075 my explorer bumped (F-attacked) a sleeping
  bugbear; the room was full of sleeping monsters (bugbears, gnomes with wands and crossbows,
  kobolds, a gnomish wizard) and they all woke up. Dead at T1119. SELF.
- **Life 16 result: seed 116, killed by a bugbear, Dlvl 6, T1119, no hunger.**
- Fix: farlook says "asleep": do not attack, block that square for pathing (cleared every 50 turns).

## Life 17: seed 117

- Runs 45-47. Stuck on Dlvl 3 from T505 to death at T4632 (elf zombie). First cause: a
  lichen-type 'F' had moved into the only doorway of a room after I passed it, and my BFS
  treated any F it had not farlooked as a wall, so it never went next to it to farlook.
  Fixed in run 47 (unknown F = passable), but the level still did not yield a '>' in 2,000
  more turns; I had no map print to see why. SELF (the whole life, ~4,100 turns).
- Prayed 3 times for Weak hunger (T2643, T3903, T4600), all heard.
- **Life 17 result: seed 117, killed by an elf zombie, Dlvl 3, T4632, hunger: 3 prayers for Weak.**
- Fix: any F counts as passable/attackable at HP >= 25 (mold passive damage is d(lvl+1, n),
  survivable); print the map every 200 turns of search mode.

## Life 18: seed 118

- Runs 48-49. Stairs close: Dlvl 4 at T233 (XL2, 27 HP), the Mines. A gnome lord with a bow
  plus dart throwers took 27 HP in about 4 turns; HP never showed < 1/7 at the start of my
  turn, so no prayer. GAME/variance.
- **Life 18 result: seed 118, killed by a gnome lord, Dlvl 4 (Mines), T254, no hunger.**

## Life 19: seed 119

- Runs 50-51. Steady: Dlvl 6 at T1114 (XL3). A fresh rothe corpse was "Rotten" and blinded me.
  Killed at T1295 by a rabid rat's poisonous bite ("The poison was deadly...", an instadeath
  roll without poison resistance) with 13/46 HP. GAME.
- **Life 19 result: seed 119, poisoned by a rabid rat, Dlvl 6, T1295, no hunger.**
- GAME (src/eat.c eatcorpse): every non-lichen/lizard corpse has a 1/7 rottenfood() roll however
  fresh (blind, confused, or unconscious). Corpses now only when est. nutrition < 200.

## Life 20: seed 120

- Runs 52-53. Dlvl 5 at T639 (XL3). Prayed T705 (low HP). Died T829 to a dwarf: 9 misses
  out of 10 swings (dwarves often wear a mithril coat + iron helm, so AC ~0-2 against my
  to-hit of about 1 + level 4 + 1 for the sword). GAME.
- **Life 20 result: seed 120, killed by a dwarf, Dlvl 5, T829, no hunger.**

## Life 21: seed 121

- Runs 54-55. Mines from Dlvl 3 or 4; a hole took me 4 -> 6; Dlvl 7 at T648 (XL5).
  Then ~1,700 turns on Mines Dlvl 7: the only way on went through a web and I answer "n" to
  "Really step into that web?" outside search mode (my own rule from life 6), while search
  mode is useless in the Mines (no hidden passages). SELF (1 run, ~1,700 turns).
- 4 prayers, all heard (T1654 hunger, T2412 HP, T2721 hunger, T3244 HP).
- Dlvl 9 at T2877. Killed at T3248 by a gargoyle (3 attacks, AC -4) right after a prayer.
- **Life 21 result: seed 121, killed by a gargoyle, Dlvl 9 (Mines), T3248, hunger: 2 prayers for Weak.**
- Fix: step into webs whenever HP >= 60%.

## Life 22: seed 122

- Runs 56-57. Dlvl 4 needed ~200 turns of search mode, then Dlvl 7 at T1718 (XL5, 57 HP).
  On arrival: a killer bee (AC -1, poison) took 8 misses to kill, then a Woodland-elf (ignores
  Elbereth) finished me at T1750. GAME.
- **Life 22 result: seed 122, killed by a Woodland-elf, Dlvl 7, T1750, no hunger.**

## Life 23: seed 123

- Runs 58-59. Dlvl 7 at T1173 (XL4), Dlvl 8 at T1642 right after a prayer. Killed at T1675
  by a giant spider (level 5, fast, strong poison bite) at XL5. GAME.
- **Life 23 result: seed 123, killed by a giant spider, Dlvl 8, T1675, no hunger.**
- GAME (src/hack.c test_move): auto-opening a door by walking into it takes no time
  (context.move is set only if the hero moved), so took_time False there is right, not an SDK bug.

## Life 24: seed 124

- Runs 60-61. Dlvl 7 at T1309 (XL4), then ~600 turns in search mode on Dlvl 7. Prayed T2075
  (HP, heard). Dlvl 8 at T2155. Fainting from hunger at T2398 with no food: my desperate rule
  prayed only 323 turns after the last prayer -> "Thou art arrogant, mortal" and a level
  drain. Fainted again and was killed by a wererat at T2541. GAME/SELF (hunger).
- **Life 24 result: seed 124, killed by a wererat (while Fainted), Dlvl 8, T2541, hunger: yes.**

## Life 25: seed 125

- Runs 62-63. Dlvl 4 at T276, then stuck on Dlvl 4 until T3185 (2,900 turns): the up-stair
  closet ("|@<|") had a FLOATING EYE in its only exit, and I never melee 'e' (paralysis).
  Search mode searched the closet walls for 2,900 turns. 4 prayers all heard. Somewhere the
  long sword was lost ("You begin bashing monsters with your bare hands"). Finally the eye
  moved; Mines Dlvl 5-6, killed by a werewolf (@ form ignores Elbereth) at T3491. SELF.
- **Life 25 result: seed 125, killed by a werewolf, Dlvl 6 (Mines), T3491, hunger: 3 prayers for Weak.**
- Fix: in search mode with an adjacent 'e', throw the dagger (b) at it (up to 6 times per level).

## Life 26: seed 126

- Runs 64-65. Dlvl 9 at T1530 (XL4). Search mode on Dlvl 9 from T1563. Prayers at T241, T1179,
  T1889 (hunger), T2281 (HP, heard) - but a werewolf had summoned a pack (winter wolf, wargs,
  wolves) and the warg killed me the turn after the prayer, T2282.
- **Life 26 result: seed 126, killed by a warg, Dlvl 9, T2282, hunger: 1 prayer for Weak.**

## Summary (65 nhsdk runs)

| seed | end | Dlvl | T |
|---|---|---|---|
| 101 | hobgoblin (fainted) | 4 | 1764 |
| 102 | gold golem | 7 | 3595 |
| 103 | turn cap | 5 | 5008 |
| 104 | crossbow bolt | 4 | 755 |
| 105 | pony | 8 | 1153 |
| 106 | dingo | 6 | 1668 |
| 107 | werejackal | 5 | 255 |
| 108 | hill orc | 7 | 1543 |
| 109 | wand (shopkeeper) | 4 | 985 |
| 110 | human zombie | 6 | 2234 |
| 111 | rock mole | 5 | 815 |
| 112 | ogre (fainted) | 10 | 3836 |
| 113 | rothe | 5 | 1759 |
| 114 | gnome king | 5 | 684 |
| 115 | Uruk-hai | 6 | 1306 |
| 116 | bugbear | 6 | 1119 |
| 117 | elf zombie | 3 | 4632 |
| 118 | gnome lord | 4 | 254 |
| 119 | poisoned by rabid rat | 6 | 1295 |
| 120 | dwarf | 5 | 829 |
| 121 | gargoyle | 9 | 3248 |
| 122 | Woodland-elf | 7 | 1750 |
| 123 | giant spider | 8 | 1675 |
| 124 | wererat (fainted) | 8 | 2541 |
| 125 | werewolf | 6 | 3491 |
| 126 | warg | 9 | 2282 |
