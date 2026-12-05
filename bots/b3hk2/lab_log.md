# b3hk2 lab log

Playtest: seeds 101, 102, ... in order; human lawful female Valkyrie; runs
counted as `nhsdk run` invocations (60-80 total). Tags: INTERFACE / GAME / SELF.

## Run log

- R1-R3: character creation probes (press n; menu rows; full create). Creation
  done on run 3 of the session (seed 101). Cost: 2 runs. INTERFACE: first
  creation pass matched "Valkyrie" against the non-selectable header row
  ("Valkyrie <race> female <alignment>") and printed noise; select by text
  works once only selectable rows are filtered. Tag INTERFACE (minor).
- R4: play.py ImportError-like crash: `@dataclass` inside a script loaded by
  `nhsdk run` (spec loader, module not in sys.modules). Cost 1 run. SELF.
- R5: first dive: oscillated between two corridor squares (frontier = any
  walkable square next to blank rock; blank rock never becomes known).
  Cost ~1 run. SELF. Fixed with a visited set per depth.
- R6: stuck on D1 for 300 turns searching: open doors (brown `|`/`-`) were not
  walkable in my BFS. SELF. Fixed by colour check.
- R7: reached D3 T583 at HP40/40.
- R8: D4 T885.
- R9: ate in a loop with no food: "You don't have anything to eat" does not
  take time, so the loop never advanced. SELF. Cost about 1 run and 300
  iterations of nothing.
- R10: a floor "tin here; eat it?" prompt answered by my `d` key; loop. SELF.
- R11: DIED. Seed 101, Valkyrie, Gnomish Mines Dlvl 6, T1422, poisoned by a
  tainted gnome lord corpse (ate old corpses from the floor while Hungry, no
  food in pack). Hunger involved. Cause: SELF (food policy), GAME (rotted
  corpse). The Valkyrie had no food ration at start; nothing in the tutorial
  or learnings said so. Reached Dlvl 6 (Mines branch, entered by '>').

- R12-R13: seed 102 created (menu prefs now filter selectable rows, so one
  run does creation + play). Died R14: killed by a gecko on D3, T426, XL1,
  max HP 16. SELF: the monster test used isalpha(), and ':' (gecko) is not a
  letter, so the bot rested ('count s') beside it. Cost one life.
- R15-R21: seed 103. Locked doors looped (bad set reset each time; fixed by
  kicking, `^D` + dir, up to 6 kicks). A shop door: "You see no door there"
  loop on a spellbook drawn as '+' (SELF, fixed). A shopkeeper '@' swung at
  145 times (SELF, fixed by a swing limit). XL gate `xl >= depth` kept the
  bot on D4 for ~700 turns; loosened to `xl + 1 >= depth`.
- R22: DIED. Seed 103, Gnomish Mines Dlvl 6, T2402, killed by a gnome while
  eating a corpse with a hostile next to it (SELF: eat ran before the fight
  check; now fight first). Max HP 37, XL4. Hunger involved (no food, ate a
  gnome corpse). Took the Mines '>' because the bot did not check which stair.
- R23-R31: seed 104. Stuck on Dlvl 3 for about 2000 turns: the explored part
  had no visible '>' and the way on was behind a hidden or unlit connection
  I could not find. SELF: frontier logic (wall glyphs, travel 'stopped' that
  never moved, attempt caps added late). Cost about 8 runs.
- R31: DIED. Seed 104, Dlvl 3, T2984, XL3, max HP 26, killed by a werejackal
  (with jackals). GAME + SELF: the bot kept exploring at 12/26 HP and kept
  fighting; no retreat rule, prayer only below about 5 HP.

- R32-R39: seed 105 (ITERS raised to 400 per run). Shopkeeper "You do not
  owe X anything" replies while swinging: now marks the square peaceful.
  "travel to > failed: stopped" loop, about 20 iterations (SELF, the
  stairs were behind a monster; the bot did not check for it).
- R39: DIED. Seed 105, main dungeon Dlvl 4, T3445, XL5, max HP 56, killed by
  a wererat and the rats it summoned. Fought down from 56 HP to 4 with no
  retreat. The prayer rule (HP <= 8 at max 56, 1000 turns since the last
  prayer) did not fire in time. Hunger: no, but "no food" messages again.
  Cause tags: GAME (summons) + SELF (no escape rule, prayer gate too long).

- R40-R41: seed 106. DIED on R41: Dlvl 3, T1046, max HP 40, killed by a
  goblin while paralysed. The bot meleed a floating eye ('e', blue) at T970
  ("You hit the floating eye!"); its attack logic treated every letter as a
  foe. SELF: no monster-specific rule. Now 'e' is never a melee target. Known
  NetHack rule (GAME): melee-hitting a floating eye without reflection or
  blindness paralyses you for a long time.

- R42-R44: seed 107. DIED on R44 at Dlvl 7 (Gnomish Mines), T1505, XL6, max
  HP 58, killed by a gnome while praying. SELF, found at the death: all
  bot memory lived in module globals, and each `nhsdk run` is a fresh
  process, so the 1000-turn prayer gate reset on every run (the second
  prayer came 614 turns after the first and angered the god). Fixed:
  bots/b3hk2/memory.json keeps the prayer and no-food turns and the Mines
  stairs. The stairs were in the Mines because the stair text does not name
  the branch ("There is a staircase down here.", observed on 4 stairs).
- R45 (seed 108): Ctrl-O (`^o`) overview gives the branch. Format observed:
  "The Dungeons of Doom: levels 1 to 4 / Level 4: <- You are here. / Stairs
  down to The Gnomish Mines. / The Gnomish Mines: ... / Level 5: <- You are
  here." The Mines are found by checking the heading above "You are here".
  The first version went up one iteration too late (the bot had walked off
  the arrival stair). Now checked right after the '>' press. INTERFACE gap
  (the stair text does not say the branch) cost about 3 lives.
- R47: DIED. Seed 108, Mines Dlvl 6, T1654, max HP 48. Killed by gnomes while
  resting ("rest" = count s, with HP falling 17 -> 5 between iterations;
  attackers out of view in the dark). SELF (no retreat, rest under fire) and
  GAME (dark Mines, ranged gnomes).

## Life 1: seed 101
- How it ended: poisoned by a rotted gnome lord corpse, T1422, Dlvl 6 (Gnomish
  Mines), hunger involved (Hungry from T~1100, no food; ate old corpses).
- Deepest: Dlvl 6.

## Observations
- The `nhsdk` session starts at a question; run one script to do creation.
- Descending through the first '>' found took me into the Gnomish Mines (no
  rooms, irregular walls) at Dlvl 6. Mines are a dead end around Minetown
  (Mines bottom ~Dlvl 10-13). Not verified how to tell the branch from the
  screen yet.
- Helpers that worked: travel (arrived/stopped), travel_to('>'), settle,
  game.count('s', 20) for resting, game.last.took_time for refused actions.


## Final summary (runs 1-68, session end)

Runs used: 68 `nhsdk run` invocations (incl. 2 probes, 1 refused menu answer,
2 runs against a session that had already closed). Target was 60-80.

Lives (seed: how it ended, deepest Dlvl, final turn, hunger?):
- 101: poisoned by a rotted gnome lord corpse, Gnomish Mines Dlvl 6, T1422, XL6, max HP 51. Hunger: yes.
- 102: killed by a gecko, Dlvl 3, T426, XL1, max HP 16. Hunger: no.
- 103: killed by a gnome while eating a corpse, Gnomish Mines Dlvl 6, T2402, XL4, max HP 37. Hunger: yes.
- 104: killed by a werejackal, Dlvl 3, T2984, XL3, max HP 26. Hunger: no (stuck on Dlvl 3 for about 2000 turns first).
- 105: killed by a wererat and summoned rats, Dlvl 4, T3445, XL5, max HP 56. Hunger: no.
- 106: killed by a goblin while paralysed (meleed a floating eye), Dlvl 3, T1046, XL3, max HP 40. Hunger: no.
- 107: killed by a gnome while praying (prayer clock lost between runs), Gnomish Mines Dlvl 7, T1505, XL6, max HP 58. Hunger: no.
- 108: killed by gnomes while resting under fire, Gnomish Mines Dlvl 6, T1658, XL5, max HP 48. Hunger: no.
- 109: NOT a death. Stuck on Dlvl 3 behind a floating eye in a corridor (T~3750, XL4, HP 40/40). Ended by me (see report): `nhsdk stop --abandon` did not kill the process, so I sent SIGTERM to my own session pid, and the save was not kept.
- 110: killed by a newt while fainting from hunger, Dlvl 3, T2222, XL3, max HP 32. Hunger: yes. Alive-state at end: dead.

Top time sinks (tags): see the report message.
