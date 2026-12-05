# op2 lab log

## Life 1: Agent, lawful dwarven Valkyrie

Runs (script: purpose -> result):
1. create.py: first version matched "valkyrie" against the *menu title* ("Valkyrie <race> female ...")
   before checking rows, so it looped on a race menu without selecting. SELF bug, 1 run.
2. create.py fixed: match patterns against selectable rows only. Character created, tutorial declined.
3-4. keys.py "@": autopickup was OFF at start; '@' toggled it to "ON, for all objects", toggled back. 2 runs (GAME knowledge).
5. peek.py: verified map coords == NetHack coords (cursor (24,5) on '@'), pet is drawn with style 32 (inverse).
6. explore.py (80 actions): BFS frontier explorer works.
7. explore.py: got "stuck" in a doorway: diagonal step out of a doorless-looking doorway fails *silently*
   (no message, no turn).  Cost 2 runs + dbg.py x2.  GAME/INTERFACE: no feedback at all for an illegal move;
   I could only detect it by comparing hero position before/after.  Fix: treat any passable cell between two
   wall segments as a doorway (no diagonals), and remember failed edges.
8. explore.py crashed: IndexError in obs.cell(x, 21) when hero on bottom map row. SELF bug (bounds).
9. explore.py: reached Dlvl 2, XL3, T1098.  Dlvl 2 shows two '>' (one is probably the Gnomish Mines branch).
10. explore.py: oscillated ~800 turns between the two '>' on Dlvl 2: I stored only one "down" coordinate and,
    standing on one '>', the only visible '>' was the other one.  SELF bug, 1 run + 800 turns.
11. keys.py ">": went down by hand. Dlvl 3 has rooms (main dungeon, not Mines).
12. explore.py: **DEATH 1** (Dlvl 3, T2338, XL3).  My fight rule attacked any adjacent letter, including a
    floating eye (blue 'e').  "You are frozen by the floating eye's gaze!" then a goblin hit me ~13 times while
    paralysed.  GAME decision/knowledge (I knew the rule, just didn't encode it) + SELF.  Also: death ends the
    script with lib.Stop from settle() ("Do you want your possessions identified?" was escaped by my generic
    yn handler, fine).

Fixes for life 2: never melee 'e', non-lichen 'F', 'j'; treat them as blocked squares.

## Life 2: Agent, lawful dwarven Valkyrie

13. create.py: fine (1 run).
14. explore.py: Dlvl 1->2, full explore, XL2.
15. explore.py: **DEATH 2** (Dlvl 3, T719).  Walked into a general store; my fight rule hit the adjacent '@'
    shopkeeper with `F`+dir.  NO "Really attack?" confirmation appeared (I had a handler for that prompt and
    relied on it).  Shopkeeper got angry, wand of striking, dead.  GAME/INTERFACE surprise (F skips the
    peaceful confirm, or confirm is off) + SELF (relying on a prompt to protect me).
    Fix: farlook (';' + position) every target before attacking, skip anything "peaceful", avoid by name.

## Life 3: Agent, lawful dwarven Valkyrie

16. create.py ok.  The start had a kobold zombie in the room.
17-20. look.py / menu.py: first ';' (farlook) opens a one-time "Tip: Farlooking..." MenuNeed (mode none)
    *before* the position prompt.  My first look.py sent position() to the menu -> InvalidAction(kind) and
    left the game sitting in that menu; the next run's ';' was refused too.  INTERFACE: 4 runs to learn
    that a tip menu can be interposed.  Fix: lib.farlook() answers MenuNeed with select([]) then position().
    Farlook text looks like "r        a rodent (wererat) [seen: normal vision, infravision]",
    and has "peaceful"/"tame" for those.
21. explore.py: Dlvl 3, XL3.
22. explore.py: "You don't have anything to eat." -- a dwarvish Valkyrie in 5.0 starts with a dwarvish
    spear, dagger, +3 small shield, oil lamp and NO food.  My eat loop spun.  GAME knowledge (I assumed
    a food ration), 1 run.
23. explore.py: bitten by a wererat -> lycanthropy.  Prayed when Weak from hunger (prayer fixed only hunger),
    then "You turn into a wererat!", dropped spear and shield, explorer kept going in rat form, fell down
    stairs to Dlvl 4 without my gear.  Elbereth attempts in rat form produced "The 'F' prefix should be
    followed by a movement command" because E failed (no hands) and my '-' / text keys went to the
    command prompt.  SELF (engrave helper assumes the prompts appear) + GAME.
24. explore.py (rat form, no descents): rothe killed rat form -> "You return to dwarven form!", then hit me
    bare-handed down to 7 HP; Elbereth scared it.
25. rest.py: **DEATH 3** (Dlvl 4, T1848).  W=b ("w" then "b") printed "You have no secondary weapon readied."
    and 's' next to a monster printed "You already found a monster.  Use 'm' prefix to force another search."
    (no turn passes!).  The rothe came back and killed me.  GAME decision: resting at 11/49 HP next to a
    rothe instead of taking the up stairs 5 squares away.  Found the death messages only by grepping
    .nhsdk/bots/op2/transcript.jsonl because the script died with lib.Stop before printing them.

## Life 4: Agent, lawful human Valkyrie (human this time: starts with a food ration)

26. create.py (race human), inv.py: a, +1 spear; b, dagger; c, +3 small shield; d, food ration; e, oil lamp.
27. explore.py: stopped "searched enough" inside a shop doorway: "You stop.  Your kitten is in the way!"
    repeated; my stuck logic blocked the square and then found no path.  SELF, 1 run.  Fix: wait on
    "in the way", clear blocked squares before giving up.
28. explore.py: **DEATH 4** (Dlvl 2, T2823, XL2).  Statues are drawn with the monster's letter ('x').
    Farlook said "x  a xan or other ... or a statue (a statue of a grid bug)" but my classifier only looked
    for "peaceful"/"tame", so it called it hostile and I hit it 2081 times ("You harmlessly attack a
    statue.").  Because a "monster" was adjacent the eat-from-pack branch never ran; prayer fixed hunger
    twice, then I fainted and jackals killed me.  SELF bug, 1 run, ~2100 turns, 1 death.  A per-target
    attack cap would have caught it.
29. explore.py: Dlvl 1->4 in 1270 turns, XL3 (diving with XL_MARGIN=1).
30. explore.py: **DEATH 5** (Dlvl 5, T1335, XL4).  Hill orc + kobold + black naga hatchling.  Elbereth made
    them flee, prayer at HP 3 healed me fully (good), but I then attacked from the Elbereth square (erases it),
    and my "elb" flag still said "Elbereth here", so at low HP I just stood and searched while the hill orc
    hit me from 45 to 0.  SELF bug.  GAME: diving to Dlvl 5 at XL4 was too fast.
    Fixes: forget Elbereth after attacking; if hurt while on Elbereth, fight back; XL_MARGIN=3.

## Life 5: Agent, lawful human Valkyrie

31. create.py.  (My sed to set XL_MARGIN=3 silently didn't match; SELF, noticed 2 runs later.)
32. explore.py: Dlvl 1->4 in 953 turns, XL4.  The first '>' my explorer reached on Dlvl 2-4 was the Gnomish
    Mines branch, so I'm in the Mines (human: gnomes/dwarves hostile).  Decided to stay (simple maps, XP).
33. explore.py: **DEATH 6** (Dlvl 6 Mines, T2632, XL6).  Starved: ate the only food ration ~T1000, prayed
    for hunger ~T1700, my prayer rule (1000 turns) blocked a second prayer, fainted repeatedly next to a
    dwarf mummy and a raven.  GAME (food management) + SELF (hard 1000-turn prayer rule).
    Fixes: eat every safe fresh corpse when not Satiated; pick up food seen ("You see here a food ration");
    on Weak pray if >500 turns since last prayer (a too-soon prayer just says "displeased"; retry later).

## Life 6: Agent, lawful human Valkyrie

34. create.py
35. explore.py: **DEATH 7** (Dlvl 3 = Mines level 1, T822, XL2).  Went into the Mines again at XL2.  At low HP
    my "rest with 20s when nothing adjacent" rule kept searching while gnome lords shot crossbow bolts and
    darts and a gnome zapped a wand of striking from out of reach ("You stop searching." each time).  GAME
    decision (Mines at XL2; resting in line of fire) + SELF (rest rule ignores ranged attackers).
    Fixes: detect the Mines with #overview and avoid that '>'; flee upstairs from further away; when
    resting is interrupted by damage, move (flee/fight) instead.

## Life 7: Agent, lawful human Valkyrie

36. create.py, ov.py: #overview text is "The Dungeons of Doom:\n   Level 1: <- You are here." (an AckNeed/menu);
    usable to tell Mines from main dungeon.
37. explore.py: **DEATH 8** (Dlvl 2, T357, XL1, 16 max HP).  "Click!  You trigger a rolling boulder trap!
    You are hit by a boulder!  You die..."  GAME (bad luck at 16 HP; nothing to do about unseen traps).
    Also: "eating corpse ... Never mind." x3 -- newts often leave no corpse, my code walked to the square and
    pressed e anyway (harmless, 'e' then nothing; Never mind).
38. explore.py: Dlvl 4 -> 6 (main dungeon; no Mines detection needed).  Acid blob corpse: "You have a very bad
    case of stomach acid" (HP loss) -> removed from my safe list.  A food ration gave "Blecch! Rotten food!"
39. explore.py: Dlvl 6 explored; stopped "searched enough".  Added search spots (dead ends, wall-hugging squares).
40. cells.py/peek.py/dbg.py: objects piles are ALSO drawn inverse (style 32) like the pet -- "inverse" is
    not a reliable pet marker.  INTERFACE surprise, cost 2 runs.  (hilite_pile, presumably.)
41. explore.py: **DEATH 9** (Dlvl 6, T3403, XL5->4).  Starvation again.  Found 2 hidden doors but the level
    was a dead end; spent ~1300 turns searching with no food.  Prayed for hunger 800 turns after a
    successful prayer: "You feel that Tyr is displeased." twice, third time "Thou art arrogant, mortal.
    Thou must relearn thy lessons!" (level drain), then fainting + rock mole + grid bug killed me.
    GAME knowledge: too-soon prayer is NOT free (my assumption from memory was wrong).  A kobold lady had
    picked up a food ration and died next to me; I never went to get it.  SELF.
    Fix: food hunt (visit unchecked '%' squares when carrying no food), pick up from piles, 900-turn rule.

## Life 8 (lives numbered by character; this is character 9): human Valkyrie

42. create.py; explore.py: Dlvl 1->4 by T1361 (XL2).  The kitten fell through a trap door.
43. explore.py: Dlvl 6, XL4, T3060; prayed for hunger at ~T2900 (well-pleased).
44. explore.py: **DEATH 10** (Dlvl 7 = Oracle level, T3597, XL5).  A gold golem hit twice per turn; Elbereth
    did not stop it ("You write in the dust" then "The gold golem hits!"), no prayer available
    (prayed 700 turns earlier), up stairs ~40 squares away so my flee rule (<=12 steps) didn't fire.
    GAME (too deep for XL5/AC6, no escape items) + SELF (flee radius).  Deepest so far: Dlvl 7.

## Character 10: human Valkyrie (last)

45. create.py; explore.py: stopped in a corridor between a floating eye and a red mold (both on my avoid list).
    "Things that are here: a ruby ring | a food ration | a black potion" was seen but not picked up: the
    message was consumed by the settle() inside step(), and my loop only looked at the *next* settle's
    messages.  SELF bug.  Fix: lib.RECENT accumulates every message settle() sees.
46. explore.py: threw the dagger at the floating eye, picked it up again ("b - a +0 dagger (at the ready)"),
    picked up the food ration, Dlvl 3.  Then ~3000 turns lost: my search-spot finder oscillated between two
    corridor squares because the hero's own square reads '@', not '#', so my dead-end test failed where I
    stood.  SELF bug.  Prayer fixed hunger twice in that time.
47. explore.py (V=1 verbose): found the oscillation from the per-step trace.
48. explore.py: hidden door found; yellow mold appeared in the corridor.  throwat.py: only one dagger.
49. keys.py "FhFh...": meleed the yellow mold (stagger only), killed it.
50. explore.py: another hidden door; dead-end loop again ("You don't have that object." x many: tried to
    throw a dagger I no longer had).  SELF.
51-53. goto.py x3: "Really step into that web?" (yn) was escaped by my generic handler 12 times; added a 'y'.
    Got the dagger back from a pile.
54. explore.py: ran 3000 *actions* in zero game turns: "no path; clearing blocked squares" loop next to a
    floating eye.  SELF.
55. explore.py: **DEATH 11** (Dlvl 3, T8650).  Starvation: dead-end level, too-soon prayer ("Thou art
    arrogant, mortal" -> lost a level), fainted, jackal + grid bug.  Stopped here (~78 runs).
