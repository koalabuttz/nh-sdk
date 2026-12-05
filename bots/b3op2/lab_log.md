# b3op2 lab log

Human lawful female Valkyrie. Approach: a library (lib.py) with frontier
exploration (travel to nearest known walkable square bordering never-seen
blank), melee by moving into adjacent monsters (decline "Really attack?"),
prayer at low HP / Weak, Elbereth fallback, eat inventory food when Hungry,
descend when level is explored (or >1200 turns on level). play.py is the
main loop, bounded by wall time and turns per run. state.json persists
per-level exploration memory between runs.

## Life 1: seed 101

- R1 create.py: character creation by menu text. Worked first try
  (Valkyrie skips the gender menu, only human/dwarf race offered).
  Start: +1 spear, +0 dagger, +3 small shield, food ration. Dlvl 1 T1.
- R2 probe.py: ^O overview format ("The Dungeons of Doom:" / "Level 1: <- You
  are here.") and inventory via 'i' menu rows. A failed mypy check before
  that did not touch the game (used `nhsdk check` afterwards to avoid
  wasting runs).
- R3 play.py: T1 -> T3001 (turn cap). Explored Dlvl 1, descended to Dlvl 2,
  XL3. Prayed for hunger at T2642 ("well-pleased", fixed). Got stuck at a
  closed door: "That door is closed." = autoopen is off, so travel/moving
  never opens doors. Fixed: open with `o`+dir, kick (^D) if locked.
  SELF/GAME, ~1 run and maybe 1000 turns. Also inventory() spammed the log
  every loop while Hungry with no food (SELF, cosmetic).
- R4 play.py: doors now open ("The door resists!" = locked door kicked? no,
  it was #force/opening a stuck door; it opened on retry). Explored Dlvl 2,
  took the first '>' found, which was the Gnomish Mines branch (Dlvl 3).
  Gnome lords + a crossbow gnome took HP 30 -> 3 in 19 turns while my loop
  kept travelling toward frontiers (it ignored non-adjacent monsters and
  only reacted at HP<1/7). Prayer was on cooldown (prayed 630 turns ago),
  Elbereth did not stop the crossbow. DIED.
- **Life 1 ended**: seed 101, killed by a crossbow bolt, Gnomish Mines Dlvl 3,
  T3273, XL3. Deepest Dlvl 3. Hunger involved only indirectly (the hunger
  prayer at T2642 left prayer on cooldown when HP crashed).
  Cause: SELF (no reaction to approaching/ranged monsters, no low-HP retreat,
  no Mines avoidance).

Fixes for life 2: leave the Mines immediately (go back up, use the other
'>'), engage visible hostiles (step toward them, farlook to skip peacefuls),
retreat/rest at HP<50%, quaff unknown potions as a last resort.

## Life 2: seed 102

- R5 create.py. R6 play.py T1->T3001: D1 explored, D2 (XL3), D3. Ate the
  food ration at T740 (Hungry), prayed for hunger at T1620 and T2624 (both
  "well-pleased"). ~1600 turns on D3 doing almost nothing (see R7).
- R7 (debug): travel to a frontier returned `stopped` every turn while the
  hero never moved (it was a boulder square I counted as walkable). SELF,
  ~1600 turns + 1 run. Fix: count no-move travel as failure, give up on a
  target after 3; boulders not walkable.
- R8-R12: a floating eye sat in the only corridor west. My code refused to
  melee it (correct) but my dagger filter rejected "(alternate weapon; not
  wielded)" because it contains "wielded" (SELF, 2 runs, ~800 turns spent
  searching in place). Then threw dagger, then spear (eye.py), then
  picked up 9 darts lying nearby and killed it with darts (R13). R14
  eye2.py: ate the floating eye corpse -> telepathy ("strange mental
  acuity"), picked the spear/dagger/darts back up, re-wielded the spear.
  Floating eye cost ~1000 turns and 5 runs total (GAME + SELF).
- Lost turns here cost food: Hungry at T4474 with no food left.
- Werejackal killed at T3372 (it bit me? watch for "You feel feverish").
- R15 play.py: travel west kept returning no_progress from (60,2) even
  with the eye gone (cause not found; logged travel messages next time).
  Searched in place while Hungry -> Weak -> fainted next to a kobold. No
  hunger prayer happened even though the last prayer was ~2000 turns earlier
  (my handle_hunger ran after fight(); still unclear why it did not fire;
  SELF, cost the life). Moved hunger handling to the top of the loop and
  added a note on every hunger-status change.
- **Life 2 ended**: seed 102, killed by a kobold while Fainted (hunger),
  Dlvl 3, T4651, XL4. Deepest Dlvl 3. Hunger: YES.

## Life 3: seed 103

(Run count note: one early `nhsdk run` failed mypy before touching the game;
I count it as a run. Totals below include it.)

- R17 create. R18 play.py T1->T2501: D1, D2. Picked up a cream pie and
  pancakes (food finder via farlook works). Prayed at T393 at HP 6/16
  (worked). Then the food finder walked into a general store and picked up
  food "for sale" (farlook of an item seen from outside the shop does not
  say "for sale"), my hunger code then ATE the unpaid food ration, and a
  lichen in the shop doorway held me. fight() skipped it because I
  wrongly refused diagonal attacks into doorways -> ~2000 turns stuck.
  SELF, the whole life.
- R19 dropunpaid.py: dropped the unpaid melons/slime mold. R20 probe. R21
  pay.py: "You owe Akureyri 90 zorkmids", no gold. Shopkeeper sits on the
  inside door square while you owe (src/shk.c shk_move); leaving = robbery
  and hot pursuit. R22 shopescape.py: killed the lichen; price-checked
  shop scrolls hoping for teleportation (267/20/80 zm: none were 100/133).
- R23 quit.py: #quit. "Akureyri takes all your possessions."
- **Life 3 ended**: seed 103, quit (trapped in a shop by a 90 zm debt for
  eaten shop food), Dlvl 2, T2510, XL1. Deepest Dlvl 2. Hunger: indirectly
  (eating unpaid food is what created the debt).

Fixes: never pick up or eat anything "unpaid"/"for sale"; skip '%' squares
inside shops (a shopkeeper '@' in view / "Welcome to" message); diagonal
melee allowed; no hunger-eat of unpaid items.

## Life 4: seed 104

- R24 create. R25 play.py T1->T2507: fast and clean: D1..D6, XL4. Mines
  detection worked (went down to Mines Dlvl 4, saw branch M in ^O, went back
  up, took the other '>'). Picked up 3 food rations + tripe from the floor
  (farlook food finder), ate corpses of fresh kills, never prayed.
- R26 T2507->T2929: D6. Ate a "gnome corpse" left by a gnome mummy I had
  just destroyed: "Ulch - that meat was tainted! You feel deathly sick."
  (mummy/zombie corpses are pre-aged; SELF). Survived it somehow (no
  prayer). Then a floating eye in a corridor again + an unseen orc shooting
  poisoned arrows. My loop gave up on ~60 frontiers in a row with travel
  taking no time and hit RunawayLoop (500 actions with no time) - the
  SDK's guard did its job (INTERFACE-positive). SELF ~1 run.
- R27: threw the spear at the eye (missed), picked it up; "You have that
  readied. Wield it instead?" was answered n by my generic clear() (SELF).
  Sat on Elbereth searching at HP 17/48 while an orc I could not see shot
  poisoned arrows: two hits, dead. Elbereth does nothing against ranged
  attackers (GAME knowledge / SELF tactics).
- **Life 4 ended**: seed 104, killed by an orcish arrow, Dlvl 6, T3086,
  XL5. Deepest Dlvl 6. Hunger: no.

Fixes: never eat corpses of things I "destroy" (undead), only the named
fresh kill; flee upstairs at HP<40% when no adjacent melee enemy (ranged
damage), Elbereth only versus adjacent melee; answer y to "Wield it
instead?"; idle-loop guard (search 5 after 25 no-time iterations).

## Life 5: seed 105

- R28 create. R29 play.py T1->T3001: D1-D3 by T676, then ~2300 turns on D3
  with '>' in view: a lichen was "holding" me and fight() never attacked
  it because farlook says "a fungus or mold (lichen, holding you)" and my
  is_hostile() rejected any text containing "mold" (SELF, ~2300 turns, 1
  run, and two hunger prayers). Fix: only test the name in parentheses.
  Also: Fainting for ~100 turns because my prayer margin was 1000 turns.
- R30 probe (found the lichen). R31 play.py T3001->T4518: fought a big wave
  on D3 (XL4), D4, Mines detour avoided again, walked into a shop for a
  pancake (my in_shop() test missed it; the auto-drop of "unpaid" worked),
  prayed at HP 15/42 (fixed). A monkey stole the +3 small shield (AC 6 ->
  10, not noticed by my code). Then a giant ant (fast) at D4: Elbereth +
  's' ... "You already found a monster. Use 'm' prefix to force another
  search." The ant kept biting; dead. Prayer was 700 turns old, my margin
  900 -> no prayer.
- **Life 5 ended**: seed 105, killed by a giant ant, Dlvl 4 (deepest 4;
  Mines 5 visited for one turn), T4518, XL5. Hunger: no (fed well).

Lessons: Elbereth+search is a trap versus fast melee monsters (and 's'
does not rest next to a known monster in this version); fighting on is
better. Pray at HP<1/7 if >500 turns since the last prayer (a likely
success beats a sure death). Need armor: pick up and wear body armor /
fixed-appearance helmets/shields/boots found on the floor.

## Life 6: seed 106

- R32 create. R33 play.py T1->T3001: D1-D4 by T702, found and wore a +1
  leather armor (AC 3) via the new armor finder (farlook '[' -> pick up ->
  W). At T910 threw dagger and then the SPEAR at a floating eye in a
  corridor; a second floating eye came up behind: hero stuck between two
  eyes in a 1-wide corridor, unarmed, for ~2000 turns (SELF: throwing the
  only melee weapon; my loop then had nothing to do).
- R34 probe: inventory = shield, leather armor, slime mold. No missiles.
- R35 punch.py: decided to punch the east eye bare-handed. Every attack,
  even a MISS, gave "You are frozen by the floating eye's gaze!" for
  100-160 turns (GAME: I wrongly believed only a surviving hit triggers
  it). And punch.py had no hunger check at all: fainted and starved while
  I never used my (fully available) prayer (SELF).
- **Life 6 ended**: seed 106, died of starvation, Dlvl 4, T3554, XL3.
  Deepest Dlvl 4. Hunger: YES (direct cause).

Fixes: floating eyes are walls for my pathing; throw only daggers/darts
(never the wielded spear); pick up daggers/darts seen on the floor; every
one-off script must keep the hunger/prayer check.

## Life 7: seed 107

- R36 create. R37 play.py T1->T3001: orcish helm worn at T59 (AC 5), picked
  up a silver dagger, darts, elven dagger; lots of food rations. Then
  ~2400 turns on D3 with both '>' in view and no descent; added logging.
- R38 play.py T3001->T4928: the log showed travel to '>' returning
  `stopped` with the hero not moving (cause unknown, no message; INTERFACE?
  travel gives no reason when it cannot path). Daggers + darts killed two
  floating eyes cleanly and were picked back up (works now). Mines detour
  avoided. D4: travel to '>' at (49,5) "stopped" 35 times, then ~1100
  turns of exploring/searching. Big melee at T4760 (pony, gnome lord,
  rothe, hobgoblin...) left HP 13/51, then a fog cloud engulfed me and an
  iguana finished me. No prayer: while engulfed the map has no hero cell,
  `obs.hero` is None, and my emergency() returned early on that (SELF).
- **Life 7 ended**: seed 107, killed by an iguana (while engulfed by a fog
  cloud), Dlvl 4 (Mines 4 for one turn), T4928, XL5. Hunger: no.

## Life 8: seed 108

- R39 create. R40 play.py T1->T3008: orcish helm (T76), banded mail (T1256)
  -> AC -1. D4 by T797, then ~2200 turns on D4 without finding '>'.
- R41 play.py T3008->T6020: added boulder pushing as a fallback before
  searching: the first push opened the way west (the unexplored half of D4
  was behind a boulder in a corridor; SELF/GAME, ~2000 turns lost before
  that). D5 (Mines detour avoided again), D6, D7. Daggers thrown at four
  floating eyes, all picked back up. Four hunger prayers (T3307, T4134,
  T4984, T5828), all "well-pleased" at ~830-850 turn spacing: food is the
  limiting resource (GAME), corpses + floor rations are not quite enough.
- R42 play.py T6020->T9030: ~3000 turns on D7 without progress, three
  more hunger prayers. R43 (debug): "no search spot", everything searched.
  R44 probe2: the two '^' near '<' are magic traps. Found that the room's
  west exit is an open door (brown '-') whose outside corridor square is
  diagonal; my search-spot finder never searched door squares. R45/R46
  probe3: stood in the door, searched; an imp attacked from the corridor.
  (SELF, ~3000 turns + 4 runs.) Fix: door squares are search spots; when
  nothing is left, reset the search memory and the bad list.
- R47 play.py T9206->T9537: killed the imp, the reset found the way on:
  big fights (apes, fire ants, dwarf zombies), prayed at HP 12/53 (fixed;
  this was the first non-hunger prayer), XL7. Then went Blind (cause not
  logged; "You feel something move nearby" during the prayer) and a jaguar
  I could not see ("It hits! It bites!") killed me while my loop kept
  searching; it only attacked remembered 'I' squares once every 2 turns.
  Prayer had been used 190 turns before.
- **Life 8 ended**: seed 108, killed by a jaguar while blind, Dlvl 7
  (deepest 7), T9537, XL7. Hunger: indirectly - 7 of 8 prayers in this life
  were for hunger, so prayer was rarely available for HP.

## Life 9: seed 109

- R48 create. R49 play.py T1->T4003: ring mail at T100 (AC 3). Fast dive:
  D2 (T244) ... D8 (T2551) at XL4-5. Boulder pushing used a lot (mostly
  "in vain"). Floor food (lembas, tripe, rations) kept hunger fine. ~1400
  turns on D8: a stuck door ("The door resists!" = stuck, not locked; my
  code tried `o` once and then marked the frontier bad). SELF.
- R50 play.py T4003->T4712: retry `o` up to 10 times on "resists". The door
  opened onto killer bees + giant ants + a giant beetle. Prayed at T4703
  (HP restored), still dead 9 turns later; Elbereth at HP 3 was too late.
- **Life 9 ended**: seed 109, killed by a giant ant, Dlvl 8 (deepest 8),
  T4712, XL6. Hunger: no.

Lesson: diving to D8 at XL4-6 with AC 3 is too fast for this bot. New
rule: from Dlvl d only go down if XL >= d-1, unless stuck on the level
for 2000+ turns.

## Life 10: seed 110

- R51 create. New descent gate (XL >= Dlvl-1). R52 play.py T1->T4003: D1-D3
  by T600, then a floating eye followed me into a dead-end corridor pocket
  next to the room's east wall: hero at (23,8), wall at (22,8), eye at
  (24,8), my only dagger already thrown past it. ~2500 turns stuck,
  hunger prayers every ~850 turns (all "well-pleased").
- R53 play.py with a new lure_eye() (walk away so the eye drifts into open
  floor): never fired, the pocket is one square (bfs size 1). 4000 more
  turns of nothing, 5 hunger prayers. SELF: should have had a stop rule.
- R54 eyefix.py: looked around (wall, stone, stone...). Elbereth under me
  for 500 turns: the eye never moved (speed 1; it did not flee).
- R55 eyefix2.py: threw the spear (missed), then punched 15 times: each
  attempt froze me 50-130 turns ("You are frozen by the floating eye's
  gaze!") and the eye regenerates between punches. Futile.
- Note: I misread x coordinates for most of the session: `game.screen()`
  prefixes each map row with "NN " so string index = x + 3. Reading
  positions from obs (hero, monsters(), look) is the reliable way.
  INTERFACE (mild; the ruler is there, I ignored it).
- R56 quit.py: #quit to use the last runs on a fresh character.
- **Life 10 ended**: seed 110, quit (trapped by a floating eye in a
  one-square dead end, unarmed), Dlvl 3 (deepest 3), T~9700, XL3. Hunger:
  no (prayer kept fixing it, 9 hunger prayers).

## Life 11: seed 111

- R57 create. R58 play.py T1->T4014: scale mail (T236), orcish helm,
  orcish dagger; D8 by T3561 at XL6 (gate XL >= Dlvl-1 held). Travel to '>'
  sometimes "stopped" 4 times in a row without moving, then worked (dfails
  gate helped). At D8: big fight, HP 15/56, prayed at T3740 (fixed HP).
  Ran out of food: Fainting at T4014, only 270 turns after the prayer.
- R59 play.py: fainted repeatedly, then a mumak (way out of my league)
  walked up and killed me during a faint. Praying 270 turns after a
  prayer = "too soon" (src/pray.c: Luck -3, god angered), so I did not.
- **Life 11 ended**: seed 111, killed by a mumak while Fainted, Dlvl 8
  (deepest 8), T4057, XL6. Hunger: YES.

Fixes for life 12: flee upstairs on sight of known killers (mumak, soldier
ant, owlbear, ...); eat safe fresh corpses whenever not Satiated (already)
and also any lichen corpse.

## Life 12: seed 112

- R60 create. R61 play.py T1->T1939: D4 by T1014, then crashed with an
  IndexError in my fight(): hero on map row 20, I read row 21 (SELF, 1 run).
- R62 play.py T1939->T5595: an armor shop on D4 (the armor finder
  farlooked shop items from outside: no "for sale" until seen inside;
  nothing was bought or stolen). Tripe rations eaten ("Yak - dog food!").
  Floating eyes near the upstairs: my new lure_eye() fired every turn
  (no throttle) for ~70 turns (SELF). 4 hunger prayers. Never left D4
  in 4500 turns although '>' was in view (cause not identified; probably
  the dfails / avoid-down gates). Then a swarm (jackals, werejackal, imps,
  homunculi, straw golem, rock piercer, geckos...) at the upstairs room:
  Elbereth at HP 12/43 made several flee, but the bot kept attacking off it
  and a gecko got the last hit. Prayer 215 turns old.
- **Life 12 ended**: seed 112, killed by a gecko, Dlvl 4 (deepest 4),
  T5595, XL5. Hunger: no (4 hunger prayers kept it in check).

## Life 13: seed 113

- R63 create. R64 play.py T1->T981: XL4 on D1 (lots of kills), orcish
  helm, 10 darts. A vapor cloud sat around: "Step into that vapor cloud?"
  was answered n by my generic clear() so travel kept stopping (time
  sink, ~500 turns on D1). Then a coyote attacked me where I could not
  see it (inside/next to the cloud: "The coyote bites!" but no monster on
  the map), and my rest() loop (search 20 while HP < 60% and no adjacent
  visible hostile) kept searching, never re-checking HP or prayer: from 43
  HP to 0 by coyote bites. SELF (rest() ignored damage; prayer was unused).
- **Life 13 ended**: seed 113, killed by a coyote, Dlvl 1 (deepest 1),
  T981, XL4. Hunger: no.

## Life 14: seed 114

- R65 create. R66 play.py T1->T2650: widened "attacked by something I can't
  see" to any "The X hits/bites" message with no visible adjacent enemy,
  answered by F in a rotating direction. Bad idea (SELF): it fired on my
  own pet's messages ("The kitten misses!", "The little dog bites!" when
  the dog fought something), on "The dart hits the gas spore." (then the
  gas spore exploded next to me: HP 47 -> 26), and F'ing around very likely
  hit my little dog, which turned hostile. Also '>' at (44,5) on D3 could
  not be reached by travel for 1500+ turns (travel "stopped", no move, no
  message) although my BFS found a path - my guess: travel will not route
  over a known trap, my BFS does.
- Died at HP 4 after two Elbereths, iguana + bat + the (ex-)pet little dog.
- **Life 14 ended**: seed 114, killed by a little dog, Dlvl 3 (deepest 3),
  T2650, XL4. Hunger: no.

## Life 15: seed 115

- R67 create. R68 play.py T1->T1135: scale mail + orcish helm by T377
  (AC 1), daggers. D2 by T480. The '>' (54,5) sits in a room with an altar
  '_' and two open doors; travel "stopped" without moving and my own BFS
  stepping also failed (cause unknown; ~600 turns). Then zap_eye threw an
  orcish dagger along a line that had a gas spore in it: "The orcish
  dagger hits the gas spore. ... Boom!" chain explosion of two gas
  spores next to me. Dead. SELF (throwing along a line without checking
  what else is on it; the gas spore is gray 'e').
- **Life 15 ended**: seed 115, killed by a gas spore's explosion, Dlvl 2
  (deepest 2), T1135, XL3. Hunger: no.

## Life 16: seed 116

- R69 create. R70 play.py T1->T1969: very clean dive: D2 T253, D3 T553
  (banded mail T787), D4 T871, D5 T1213, D6 T1693 at XL4. Opened a room on
  D6 that was a throne room packed with hobbits, gnomes, hill orcs,
  bugbears, kobolds. AC had gone to 10 (banded mail lost somehow; not
  noticed by my code). Several attackers per turn took HP from above the
  prayer threshold (HP<6 or <1/7) to 0 between two checks; prayer unused.
- **Life 16 ended**: seed 116, killed by a bugbear, Dlvl 6 (deepest 6),
  T1969, XL4. Hunger: no.

## Life 17: seed 117

- R71 create. R72 play.py T1->T1711: D4 by T1098 at XL3 (no armor found,
  AC 6). handle_hunger() prayed at Weak (T1403) even though food was in
  the pack (it prays before trying to eat - SELF), so at T1711 a pony
  (kick + bite every turn) took me from ~half HP to 0 with no prayer left.
- **Life 17 ended**: seed 117, killed by a pony, Dlvl 4 (deepest 4),
  T1711, XL4. Hunger: indirectly (prayer spent on hunger with food in pack).

## Life 18: seed 118

- R73 create. R74 play.py T1->T4001: orcish helm, then PLATE MAIL at T2190
  (AC -1), 12 darts + orcish daggers, cram ration. D4 (Mines detour avoided)
  by T2463, XL5. Then a floating eye + a gas spore around the doorway of a
  potion shop; my safety rule (no throwing with a gas spore within 4) froze
  the eye handling.
- R75 play.py T4001->T8001: narrowed the rule to "no gas spore on the
  throw line"; threw at the eye, went into the shop doorway; stuck again,
  4 hunger prayers (every ~853 turns, all well-pleased).
- R76 eyefinal.py: one-off script threw darts at "the adjacent eye" without
  checking which 'e' it was: it was the GAS SPORE. Boom; the shopkeeper
  Narodnaja was caught in the explosion and got angry (SELF, fatal).
- R77 escape.py: stepped out into the doorway, an imp blocked the
  corridor, the shopkeeper (zapping a wand, hitting twice a turn) killed me
  from HP 36 in ~3 turns.
- **Life 18 ended**: seed 118, killed by Ms. Narodnaja the shopkeeper,
  Dlvl 4 (deepest 4), T~8006, XL5. Hunger: no.

## Totals and time sinks (77 runs)

- Floating eyes (GAME + SELF): stuck or killed by them in lives 2, 6, 10,
  and part of 12/18. ~6 runs and >15000 turns. Lessons: never melee (even a
  miss freezes you 50-130 turns), never throw the only weapon, eyes
  regenerate, Elbereth does not move them; keep several daggers/darts.
- Hunger (GAME + SELF): direct cause in lives 2, 6, 11; prayer budget
  consumed by hunger in most lives (prayer every ~850 turns, always
  "well-pleased"). Stuck time = food burned.
- Stuck exploration (SELF): boulders, a stuck door ("resists" = retry),
  door squares never searched, travel 'stopped' without moving. ~6 runs.
- Shops (SELF): ate unpaid food (life 3, quit), angered a shopkeeper with a
  gas spore explosion (life 18).
- Prompts answered by a generic 'n' (SELF): "Wield it instead?", "Step into
  that vapor cloud?".
- INTERFACE: few. obs.hero is None while engulfed (my code assumed it);
  travel's 'stopped' with no movement (bug report filed); `screen()` rows
  carry a "NN " prefix, so string index = x+3 (my misreads).
- SDK features that saved time: farlook via look() (name in parentheses,
  "peaceful", "for sale", object names) drove all my item/monster logic;
  travel/travel_to; game.log with turns; settle-style clearing; select by
  text for character creation; YnNeed.letters for item prompts; game.ending
  and the tombstone in the run output; RunawayLoop guard (caught one loop).
