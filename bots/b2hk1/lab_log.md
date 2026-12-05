# hk1 lab log

Valkyrie (lawful human, female forced). Runs counted by `nhsdk run` calls.

## Life 1: killed by a newt on Dlvl 1, turn 231 (SELF)

- My explore script rested with `20s` when HP < 40%, and my fight check only
  looked at letters. A newt (`:`) stood in the doorway next to me. The rest
  loop never attacked it; I kept searching while it bit me to death.
- Cost: one life (about 8 runs).
- Classification: SELF (monster detection only matched letters; rest was
  chosen before fight). Lesson: any non-terrain glyph next to you is a
  monster, and do not rest with a monster adjacent.

## Life 2 (current)

- Creation: `bots/hk1/create.py` picks Valkyrie, human, lawful, starts game,
  declines tutorial. Its menu picks worked on the second try, after I fixed
  the match order (the role menu text repeats "Valkyrie" later). Cost: 3 runs.
  Classification: INTERFACE (no way to know the menu order without looking).
- `explore.py`: first version found no frontier because closed doors
  (`+`) and room edges were not counted. Fixed by treating brown `+` as a door
  target and bumping it to open. Cost: 2 runs. SELF.
- `explore.py`: stepped on nothing; `travel` onto a closed door says
  "That door is closed." and does nothing. INTERFACE/GAME (travel does not
  open doors).
- An object on the staircase hides the `>` glyph. The staircase was seen,
  then a `(` (towel) covered it, and `find(">")` no longer saw it. Stairs
  under items are only found by walking over them ("There is a staircase down
  here."). Classification: GAME/INTERFACE (screen does not show stairs under
  items). Cost: about 4 runs of wandering.
- A `_` travel to a square that is diagonal from a doorway fails silently
  (you cannot move diagonally through a doorway). Cost: 1 run.
- `Call a fizzy potion:` LineNeed appeared out of nowhere after a fight. My
  travel helper pressed `_` into it and raised InvalidAction. Fixed by
  cancelling LineNeed in `settle`. Classification: INTERFACE (unexpected prompt).
- Reached Dlvl 2 at turn about 581 with a level 2 Valkyrie, 27/27 HP.

- Dlvl 3 to 5 went quickly (about 6 runs, turns 850 to 1700). Prayer when
  Weak from hunger worked (turn ~1619; the Hungry/Weak status disappeared
  afterwards). `eat_here` (press `e`, answer the floor prompt) was never
  needed because prayer covered it. Classification: GAME (prayer fixes Weak
  hunger; the first prayer is safe after roughly turn 300).
- Locked door: the bump message is "This door is locked."; `^D` plus direction
  kicked it open on the first try. INTERFACE-friendly.

## Life 2 death: Dlvl 7, turn 1987, killed by a black naga hatchling and a centipede while paralyzed (SELF + GAME)

- My fight loop attacked every adjacent letter with `F`+dir. One of them was
  a floating eye (`e`). "You miss the floating eye." then "You are frozen by
  the floating eye's gaze!" Paralysis lasted long enough for a naga hatchling
  and a centipede to kill me from 22 HP.
- SELF: I did not special-case `e`. GAME: never melee a floating eye unless
  blind (or with reflection...). Classification: SELF bug, GAME knowledge.
- Also SELF: my prayer rule blocked emergency prayer. Prayer was allowed only
  1000 turns after the last one; I was at 2 HP 368 turns after the hunger
  prayer, so I did not pray. Pray at low HP with a shorter gap is better than
  dying.
- Runs: about 37 by this point across all lives.

## Life 3 death: Gnomish Mines Dlvl 4, turn 272, killed by a gnome's crossbow bolts (SELF + GAME)

- Mines entrance: the `>` I took on Dlvl 2 led into the Gnomish Mines (Dlvl 3
  full of G, h, cave walls). Mines are a dead end at about Dlvl 10-13.
- I explored at 7/31 HP with a gnome shooting from range. My rest rule only
  fired when no monster was adjacent and my HP check was after the
  monster-fight branch, so ranged attackers meant I kept walking into more
  gnomes instead of retreating or resting.
- Prayer at 3 HP, turn 269: "You feel that Tyr is displeased." (prayer timeout
  still too high; nothing fixed). The Dlvl 1 prayer earlier in this life also
  did nothing useful. GAME: early prayer is not a reliable heal in this build;
  the successful one in life 2 was at turn ~1619.
- SELF: the prayer gap logic was wrong (the file I wrote as "0" blocked the
  first prayer, then the timeout was the real problem).
- Classification: SELF (exploring while low, using a ranged-attack zone
  without retreating); GAME (early prayer unreliable, Mines are full of ranged
  gnomes at XL2-4).

## Life 4 death: Dlvl 3, turn 2071, starvation (Fainted), with a food ration in the pack (SELF)

- The character had `d - an uncursed food ration` the whole time and I never
  ate it. The only eat call I had was `eat.py`, which I ran in life 1-2, not
  in life 4. My explore loop checked hunger for "Weak" only, and a 20-turn rest
  at low HP carried the hero from Hungry to Fainted without passing through a
  check. Then the hero fainted in a fight with a lichen and an ogre-sized
  monster. SELF.
- Lesson: at Hungry, eat the ration straight away (`e` then the letter).
  Corpses are a bonus.
- Runs so far: about 54.

## Life 5 death: Gnomish Mines Dlvl 3 (second Mines level), turn 1359, killed by a dwarf and gnomes (SELF + GAME)

- Again the `>` I took on Dlvl 2 was the Mines branch. A dwarf (`h`) with a
  pick-axe and a dagger-throwing gnome took me from 29 HP to 0 over about 10
  fight iterations. Prayer at 5 HP (turn 1343) did not stop the fight; the hero
  was at 1 HP on the next iteration.
- Messages in the transcript say "The dwarf gets angry!" after "You hit the
  dwarf!": the dwarf was peaceful (lawful dwarves are peaceful to lawful
  characters) and my `F` attack did not stop on a "Really attack?" prompt
  before the first swing. I am not sure the settle() answer ran before the
  hit. Classification: SELF (I attacked without checking alignment) and
  INTERFACE (the peaceful-confirm prompt is not shown to the script clearly).
- Runs so far: about 61.

## Life 6 death: Gnomish Mines Dlvl 3, turn 600, XL4, killed by a horde (SELF + GAME)

- Dlvl 2's first `>` was the Mines branch a second time (life 5 and 6). On the
  Mines level a gnome king, a gnome lord, a werejackal (I got "You feel
  feverish", i.e. lycanthropy), a large kobold, a crossbow gnome and a kobold
  all came at me. My loop fought every adjacent letter and never retreated up
  the stairs, so the hero died with 0 HP at turn 600.
- SELF: I dove into the Mines at XL2-4 with no retreat rule. GAME: Mines levels
  2-4 at XL2-4 are a horde for a human Valkyrie. The main dungeon `>` on Dlvl
  2-4 is a separate staircase; the explore script does not tell the branch
  apart, and I never checked `#overview` (Ctrl-O).
- Runs so far: about 66. Stopped here: the budget is 60 to 80, and the
  character is dead, so `nhsdk stop hk1` is not needed.
