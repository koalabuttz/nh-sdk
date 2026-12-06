# hnsn1 lab log

## Life 1: seed 101 (Valkyrie)
- Wrote play.py: frontier explorer using travel `_`, fights adjacent letters by moving into them, eats, prays.
- SELF (3 runs, ~1000 turns): frontier BFS treated every unvisited-side corridor square as frontier, bot oscillated between two corridor squares; also ':' (newt) not in monster letter set so it rested while being bitten (HP 21->4, prayed T1290).
- SELF (1 run, ~700 turns): searched ("s") next to two lichens; 's' refused with hostile adjacent (known CLAUDE.md note); F skipped by my own avoid rule.
- GAME: one food ration lasts to ~T1530 (Hungry at 813 then 1533): hunger is a real constraint within 5000 turns; only 1 ration.
- INTERFACE (2 runs): character creation menu: gender menu skipped for Valkyrie, tutorial menu comes after "Is this ok?".
- Death: Dlvl 3 (gnome lord, coyote, gnome) T1792 while resting 20 searches at HP 3/34 with monsters nearby and not praying (last prayer T1290, my threshold 900). Hunger involved (Hungry).

## Life 2: seed 102
- Dived to Dlvl 4 by T212 (fast). Then stuck on Dlvl 4 for ~1400 turns: 'no frontier' loop with random searching; my `bad` set blocked doorway frontiers permanently (SELF, 2 runs, ~1400 turns).
- Died at T1674, Dlvl 4, fainted from hunger, killed by a homunculus (hunger involved). Did not see the hunger sequence because I truncated output with head (SELF).
- GAME: prayer fixed HP at T640 so hunger prayer later needed timeout; fainting comes ~T1500.

## Life 3: seed 103
- Fast dive (Dlvl 5 at T531) then stuck 1100 turns on a Mines level: travel `_` refuses to path through a known trap (pit, teleport trap) and my BFS walked into a boulder; fixed with own step walker and answering 'y' to "Really step into that pit?" (INTERFACE/GAME, 3 runs, ~1000 turns).
- Teleport trap moved me; then fell through holes Dlvl 5 -> 7 in 20 turns; giant spider killed XL4 hero at T1676 (Hungry too, ration eaten at T1260). Killed by a giant spider, Dlvl 7.
- Learned: need XL gating for descents, Elbereth when HP low, since praying is once per ~1000 turns.

## Life 4: seed 104
- Dlvl 1-2 quick. Dlvl 3: a gas spore (gray 'e') sat in the only corridor out of a closet room; my bot refused to melee it (right) but then searched 600 turns in the closet. Killed it by throwing the spear from distance 2 (explosion radius 1) (GAME, 5 runs, ~600 turns).
- Then the level beyond was a dead end (stairs room '<' only): my search spots were chosen from corridor squares only, never room walls. Searched T1190-T3650 without finding the way on (SELF, 2 runs, ~2400 turns). Hunger prayers at T1979 and T2836 worked (so prayer works ~850 turns apart).
- Elbereth attempt answered "Never mind." (my prompt handling pressed n) (SELF).
- Died T3655 Dlvl 3, XL2, killed by a coyote/gecko pair at HP 5 (hunger: Hungry). 

## Life 5: seed 105
- Dlvl 2 and 3 each took ~600 turns of searching (SELF/GAME: hidden connections; door '+' at corridor end was never opened because travel `_` toward a closed door gives no_progress, ~3 runs, ~500 turns). Added own step walker fallback for doors.
- A coyote pack took me to HP 5; prayer at T1139 worked ("well-pleased").
- Elbereth worked once after fixing the prompt handling ("You write in the dust with your fingertip." then monsters "turn to flee").
- Died T1577 Dlvl 4 XL3: ate a dwarf ZOMBIE corpse ("Ulch - that meat was tainted! You feel deathly sick"). GAME: zombie/mummy corpses are always old. Hunger was not involved (Satiated earlier). 

## Life 6: seed 106
- Dlvl 4 took 1200 turns (T1151-2364): two floating eyes sat in the only doorway; I could not melee them, they drifted off after ~600 turns of searching elsewhere (GAME, 2 runs, ~900 turns). Hungry at T1345, ate ration.
- Died T2600 Dlvl 5 XL4, killed by a werejackal in @ form: Elbereth does not scare @ (humans), my bot kept re-engraving instead of fighting back (SELF/GAME). Hungry again at T2578 with no food (hunger involved).

## Life 7: seed 107
- Reached Dlvl 5 by T723 at XL2 (descent gate too loose). A giant bat killed me at T729 (27 HP, 3 bites per turn; Elbereth engraving took the turn). Killed by a giant bat, Dlvl 5. Hunger not involved. SELF: diving at XL2.

## Life 8: seed 108 (alive, T2546, Dlvl 2 when I hit the run cap)
- Stuck on Dlvl 2 for 2400 turns: '<' room whose corridors all dead-end; my bot's random wall searching never found the hidden exit (SELF: no systematic search; I also ignored a wand '/' in the room). Hungry T858 (ration), Weak T2228 -> prayer fixed hunger.
- Stopped because the run budget was used up, not by death.
