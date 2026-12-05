# hk1 lab log

## Character 1: lawful human Valkyrie (female, forced)

- Creation: `n` at the random-character prompt, then role/race/alignment menus, then "Yes; start game", then "No, just start play". Valkyrie starts with a +1 spear (not a long sword), +0 dagger, +3 small shield, one food ration (letter d). Pet is a kitten.
- Dive loop (`bots/hk1/dive.py`, helpers in `bots/hk1/lib.py`): BFS over the screen map, visited-set frontier, kick locked doors, fight adjacent monsters (not molds except lichens), pray at low HP, go down when XL >= 1 + dlvl//2 or no frontier remains.
- Reached Dlvl 4 at turn ~706, XL 2, HP 23/28 after about 13 `nhsdk run` calls total.
- Observations:
  - The map gives unknown rock as ' ' forever, so "unexplored" must be tracked by visited squares.
  - Doors: closed/locked '+' and open '|'/'-' are brown; diagonal moves into or out of a real door are illegal.
  - Messages: `obs.messages` repeats the last message ("This door is locked.") across iterations, so check it right after the action.
- Next: keep diving; check XL gating; eat when Hungry (food ration is letter d).

## Character 1 result: died at turn 2679 on Dlvl 6 (XL 5), fainted from hunger while fighting

- Lessons:
  - Valkyrie's one food ration is not enough past about turn 1000. Eat corpses of safe kills, pick up food, and do not wait for Weak.
  - Prayer cured lycanthropy (wererat bite) at turn 1192, and fixed hunger at turn 1686 (second prayer, ~500 turns after the first; it worked, but that was luck with the prayer timeout).
  - Statues look like monsters (`C` = plains centaur statue). Walking onto a statue is allowed.
  - Locked doors need `^D` + direction.
  - Dlvl 4 to 6 took about 1000 turns with this loop; the level 6 '>' was never found.
- Next character: pray when Weak with a long gap since the last prayer; eat corpses when not Satiated; avoid 'r' wererats; track food.

## Character 2: lawful human Valkyrie (died on dlvl 3, XL 4, turn 3892)

- Creation: the same menus, fast with `s_create3.py` (matches selectable rows by substring; the menu header row repeats the role name, so filter on `selectable`).
- Prayer for Weak (hunger) worked again at turn 1624 (first prayer for this character). Prayer for low HP is in the dive loop.
- Food: one food ration eaten at ~turn 800; second hunger at ~1620 cured by prayer. No corpses were eaten; I did not pick food up.
- Death: walked while a hostile '@' hit the hero (my bug: '@' was excluded from fighting). 

## Character 3: lawful human Valkyrie (died on dlvl 3, XL 5, turn 3412, starvation)

- Food: the one ration plus a fortune cookie was all the food. Hunger hit "Weak" at turn ~3300. The prayer then failed ("You feel that Tyr is displeased"), and a wererat was biting. Fainted and died at turn 3412.
- Lessons across the three characters:
  1. Eat corpses of every safe kill when not Satiated, and pick up food rations. The start kit has one ration (~800 turns).
  2. Pray for Weak only when no earlier prayer is recent (the bot cannot see the prayer timeout); a second prayer about 500 turns later worked once and failed once.
  3. Statues look like monsters (letters with the same colour). Pets look like hostile monsters. Both need handling in the loop.
  4. Walks must not be gated on HP; rest with 's' instead.
  5. Messages persist across no-op actions; compare turn and position to know whether an action happened.
  6. Wererats ('r') give lycanthropy; prayer cured it once.
