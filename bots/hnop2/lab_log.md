# hnop2 lab log

Run count is tracked as `nhsdk run` calls (R#).

## Life 1 — seed 101 (R1-R4)

- R1 create.py: menus answered by text (Valkyrie, human, lawful; gender skipped
  automatically, Valkyrie is female-only). "No, just start play". Works.
- R2-R4 bot.py: own Dijkstra explorer stepping one square per action (frontier =
  unvisited passable square next to blank), melee adjacent monsters with plain
  moves ("Really attack?" -> n marks peaceful), eat ration when Hungry, eat
  fresh safe kills, pray when HP<1/7, Elbereth when HP<35%. ~300 turns/2 s.
- Died T564, Dlvl 3, **Gnomish Mines**: "killed by an arrow". Took a mines
  staircase on Dlvl 2 without knowing; gnome lords / dwarf / hobbit with
  crossbow and bow. Prayed at T490 (worked, "pleased"), then at HP 9/27 wrote
  Elbereth — useless against arrows — and stood resting while shot.
- Time sinks:
  - SELF (1 life, ~0 runs): no mines detection, no branch choice. Descended at XL3.
  - SELF: resting / Elbereth while a ranged attacker shoots; ate a ration with a
    dwarf in view.
  - GAME: Elbereth does not stop missiles.
- Next: detect the Mines with #overview and go back up; approach visible
  hostiles instead of resting under fire; descend only at ~full HP and with XL
  gating; flee upstairs when low.

## Life 2 — seed 102 (R5-R13) — cap at T5000, deepest Dlvl 4 (Mines, bounced), mostly Dlvl 3

- R6: stuck ~1400 turns in a shop doorway: a lichen held me, and my attack
  picked the first adjacent monster, the peaceful shopkeeper. Moving into a
  peaceful while held gives "You cannot escape from the lichen!" (a turn, no
  "Really attack?" prompt), so the peaceful check never fired. Fix: farlook
  every adjacent monster (free) before attacking. SELF, 2 runs, ~1400 turns.
- Mines detection via #overview had a false positive: the branch level lists
  "Stairs down to The Gnomish Mines." indented under the Dungeons of Doom, so
  my parser thought the next level was the Mines. Both '>' marked Mines,
  bot sat on Dlvl 3 for ~1500 turns. Fix: only unindented lines are dungeon
  headers. SELF/GAME, 2 runs, ~1500 turns.
- Overview text: "The Dungeons of Doom: levels 1 to 4 / Level 3: <- You are
  here. / ... Stairs down to The Gnomish Mines. / The Gnomish Mines: / Level 4:"
- Then another ~2000 turns lost oscillating (unknown cause at that time),
  skipped a "There is a cram ration here; eat it?" (answered n: only corpses
  were accepted), hunger fixed by 3 prayers. SELF.

## Life 3 — seed 103 (R14-R20) — died T3319 Dlvl 4, killed by a little dog, Fainting

- Oscillation #1: stale blocked edge at a door (blocked edges never expired).
  Oscillation #2: search-spot choice flipped between two corridor squares
  because the hero's own square shows '@', not '#', so the dead-end bonus
  never applied where I stood. Found by adding decision labels to a tick
  trace. SELF, ~4 runs, ~2500 turns.
- Death: prayed for hunger at T2398, then Fainting + HP 5 at T3319: my rule
  waited 1000 turns between prayers, so no prayer. A little dog bit a fainted
  hero to death. SELF: prayer spacing too conservative (heard prayer timeout
  is ~rnz(350); major trouble only needs < 200).
- Picked up food that is lying around now (pancakes), eats floor food.

## Life 4 — seed 104 (R21-R27) — died T2819 Dlvl 6 (deepest 7), killed by an ape, XL6

- Search spot scoring now favours squares facing large blank areas. Reached
  Dlvl 5 by T1125, Dlvl 7 by T2175 — the exploration fixes paid off.
- A werejackal bite gave lycanthropy; I turned into a jackal, which dropped
  my long sword and shield (AC 6 -> 10). A prayer cured it ("You feel
  purified"). Found the shield in a pile by hand (regear.py); the long sword
  was never found. GAME, 3 runs. Added: auto wield/wear every 150 turns, pray
  on "You feel feverish".
- D7: rothe took me to 8/57; Elbereth + fleeing upstairs worked. Back on D6
  an ape pack killed me 3 turns after a successful prayer (57 HP gone).
- Next: stricter depth gate (next Dlvl <= max(XL+1, 4)), rest to 70%,
  Elbereth when 2+ hostiles adjacent below 50% HP.

## Life 5 — seed 105 (R28-R31) — died T4242 Dlvl 7, killed by a paper golem, XL6

- Bug: after a kill with no corpse, eat(corpse_ok) fell through to the
  inventory prompt and ate the starting food ration at T17 (oversatiated).
  SELF, fixed.
- Steady: D4 T982, D6 T2026, D7 T3166. Hunger handled by prayers
  (T1791, T2640, T3671) plus corpses; "Your stomach feels content".
- Death: HP 6 -> prayed (fixed) -> HP 18 -> Elbereth -> stood searching with
  `ms` while a paper golem kept hitting: the dust Elbereth had been scuffed
  (it erodes when it scares monsters) and I never re-checked. GAME+SELF.
  Fix: read the square with `:` each tick on Elbereth, fight if the word is
  gone or HP dropped.

## Life 6 — seed 106 (R32-R35) — died T3585 Dlvl 5, killed by a pony, XL5

- Dived to D4 by T381, then the XL gate held it on D4 until T2522 (XL4).
  ~2000 turns of waiting/searching for XP. SELF (plan).
- Bug: my "never melee e" rule only covered the adjacent-attack branch; the
  path-following branches attacked a floating eye 5 times (frozen 4 times,
  survived only because nothing else was near). Ate its corpse: telepathy.
  Fixed: 'e' squares are impassable, attack() refuses 'e'. SELF, 1 run.
- Death to a pony at 55 max HP; no trace kept, cause unclear (last screen:
  "EXbereth" — scuffed Elbereth, "You miss the pony"). Added an HP trace that
  prints on death.

## Life 7 — seed 107 (R36-R38) — cap (alive) at T5000, Dlvl 7, XL5

- Uneventful and safe: D4 by T467, then the XL gate held it ~1200 turns on
  D4 and ~800 on D6 (waiting = searching on the '>'). Hunger: 2 prayers.
- A monkey stole the shield at T4979 (AC 6 -> 10).
- Gate time override lowered 1200 -> 700 turns on a level.

## Life 8 — seed 108 (R39-R41) — cap (alive) at T5000, Dlvl 6, XL6

- Oracle level (D6): '>' known, but the only corridor east was full of webs
  ('"'). Every "Really step into that web?" got my default `n`, the step was
  marked blocked, the search planner ran out of squares: "nothing to search;
  waiting" from ~T2500 to T5000. SELF+GAME, ~2500 turns. Fix: say yes to
  harmless traps (web, pit, falling rock, squeaky board, rust, bear trap,
  arrow, dart, magic trap, teleport), still no to the rest.
- Floating eyes in corridors made the explorer flip between two goals for
  a while (stuck detector breaks it).

## Life 9 — seed 109 (R42-R43) — died T2424 Dlvl 5, killed by a giant rat, XL4

- Wererat summoned a rat pack; rabid rat's poisoned bite + two others took
  HP 20 -> 0 in one turn (HP was 59%, above every threshold I had). GAME.
- Gate held it on D5 waiting (searching on '>') for XL5 from ~T1832.
- Change: Elbereth when 3+ hostiles adjacent below 75% HP.

## Life 10 — seed 110 (R44-R47) — cap (alive) at T5000, Dlvl 3, XL2 — wasted

- A gas spore (gray 'e') sat next to the only way on, beside a yellow mold.
  'e' squares are impassable to my planner (to avoid floating eyes), so the
  bot searched in place from ~T1500 to T5000, fed by prayers. Chasing the
  stationary yellow mold also made it oscillate. SELF, ~3500 turns, 3 runs.
- R46-R47: added "throw the spare dagger at an 'e' in line 2-6 squares away,
  back off first if adjacent" and non-lichen F squares impassable / never
  chased — but the throw check only ran when no hostile was adjacent, and the
  adjacent spore counted as one, so it never fired. I ran it for 2500 turns
  without a short test first. SELF.
- Counted searches could overshoot T5000 (ended at T5015); counts now stop at
  the cap.

## Life 11 — seed 111 (R48-R51) — died T4064 Dlvl 3, killed by a giant ant, XL5

- R50: throwing the spare dagger at a floating eye from 2 squares worked
  ("You kill the floating eye!"). Gas spores (gray e) may now be meleed at
  HP >= 28; only yellow/green/red molds are avoided (a shrieker had blocked
  the way).
- Death, a bad SELF bug: `self.peaceful` held *squares*, and a peaceful
  dwarf had stood on the square next to the '>' earlier. Later a giant ant on
  that square was never attacked; the bot "rested" while bitten from 52 to 0.
  Also oscillated ~150 turns trying to reach the '>' (path flipping around
  the peaceful dwarf). Fix: peaceful marks last one tick (farlook again each
  tick); stuck on [descend] -> explore for 300 turns.

## Life 12 — seed 112 (R52-R53) — died T1191 Dlvl 5, killed by a dwarf king, XL5

- The 700-turn override took it to D5 at XL1 (T924). It levelled to XL5
  fast, then my "chase visible hostiles" walked it into a throne room of
  sleeping monsters (farlook said "asleep"), killing them one by one until
  the dwarf king woke and hit for 12+ a turn. SELF, the whole life.
- Fix: never chase a monster farlook calls asleep.

## Life 13 — seed 113 (R54-R55) — died T23 Dlvl 1, killed by darts (unseen thrower)

- Hit by darts from the dark at T15; rest branch kept searching in place;
  HP 2 at T18 but no prayer possible yet (prayer timeout starts ~300, my
  first-prayer rule is T>=200). GAME+SELF. Fix: if HP drops while resting,
  step back along the trail for up to 4 squares.

## Life 14 — seed 114 (R56-R57) — died T1202 Dlvl 5, killed by a gnome king, XL4

- Again the 700-turn override took an XL3 hero to D5 (T1142), into a crowd
  (gnome king, kobold lord, hobgoblins, gnome lady with darts). Retreat
  along the trail worked for a few squares, then the gnome king (scimitar)
  took 19 -> 8 -> dead. Never prayed: HP 8/46 is above the 1/7 "major
  trouble" line, and one hit ended it. SELF (plan): overrides back to 1500.

## Life 15 — seed 115 (R58-R60) — died T3640 Dlvl 4, killed by a giant rat, XL5

- Safe start under the strict gate (D4 at T193, then XL-gated on D4).
- Lycanthropy again (prayer at T3173 "You feel purified. You return to human
  form!"); the long sword was dropped while polymorphed and never recovered,
  so it fought with a dagger (then corroded by an acid blob). GAME.
- Fainted from hunger at T3559 (prayers at T1638, T2663, T3173 used up),
  then a giant bat + giant rat took 17 -> 4 -> 0 in two turns. Hunger
  involved.

## Life 16 — seed 116 (R61-R63) — cap at T5000 (alive), Dlvl 4, XL5 — hunger

- Two oscillations on D4: search-goal flip (fixed by committing to a search
  goal for 150 turns) and then explore<->search alternating between two
  squares, because a finished search cleared the explorer's bad-target
  marks. ~2500 turns. SELF.
- Fainting from ~T4100; prayers at T4441 and T4951 were "displeased"
  (prayed too soon after the last). Hunger prayers now wait 900 turns
  unless Fainting. Stuck detector now also turns exploring off for 100 turns.

## Life 17 — seed 117 (R64-R66) — died T4196 Dlvl 4, XL5

- Floating eyes parked on the route to the '>' twice; the "level"/"descend"
  branches oscillated around them for hundreds of turns (the spare dagger
  had already been thrown and not recovered). Stuck detector now also
  pauses the stair walk.
- Werejackal again: "You feel purified" at T4168, then jackal pack +
  werejackal took 49 -> 18 -> dead around Elbereth (werejackal in @ form
  ignores it).

## Life 18 — seed 118 (R67-R69) — died T2694 Dlvl 5, killed by a giant ant, XL4

- Webs now accepted (walked through three on D4). D5 at T1858.
- Chased a giant ant pack at 35/38; two ants did 35 HP in ~9 turns while my
  hits mostly missed; HP 7 was above the 1/7 prayer line and the last prayer
  (T2340) was too recent anyway.

## Stopped at 69 runs. Summary of what holds up

- Biggest time sinks were my own explorer's oscillations (5 different causes:
  stale blocked edges, '@' hiding the dead-end bonus, search-goal flip,
  explore<->search, paths around floating eyes / peacefuls). A per-tick trace
  with a decision label was what finally made each one diagnosable;
  should have been there from run 2.
- The XL gate (next Dlvl <= max(XL+1, 4)) kept lives alive longer but
  spent 700-2000 turns per life searching on a '>' waiting for XP.
- Deaths were mostly packs (apes, rats, ants, jackals, throne-room court)
  at HP above the prayer line, with no escape items.
