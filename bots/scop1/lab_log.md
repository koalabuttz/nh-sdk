# scop1 lab log

Plan: one autonomous script (`bot.py`) that creates the Valkyrie, explores
with its own BFS over the screen map (frontier = known walkable cell with an
unknown neighbour that the hero has not stood on), fights adjacent hostiles,
eats/prays, and descends. Prefer the Gnomish Mines: Minetown + Mines' End are
two milestone rungs and Mines' End is Dlvl 10-13. State is in `state.json`
keyed on `game.character`.

Run counter (nhsdk run calls): kept below per life.

## Life 1 - seed 101 (runs 1-4)

- Run 1: creation worked (menus picked by text). Toggled autopickup with `@`
  assuming it was on; it was OFF by default, so I turned it ON. SELF, 1 run.
- Run 2-3: hero oscillated between two corridor squares for ~450 turns.
  Two bugs: (a) "explored" = every cell within 1 of the hero, so dark-room /
  corridor cells next to the hero were marked done before their own
  neighbours were seen -> frontier empty at T11; (b) search-spot chooser
  skipped the hero's own square because '@' is a monster letter. SELF,
  2 runs, ~450 turns.
- Run 4: fixed (explored = squares stood on). Explored D1, D2 fine, took a
  '>' on D2 that was the Mines branch (my "yellow >" detection did not fire),
  and died on Mines 3 (Dlvl 3) at T1205, XL3: "killed by a crossbow bolt".
  The bot rested with `20s` while a gnome shot it from range; each rest
  call let two volleys land; never got to pray (HP went from >5 to 0 inside
  one counted search). SELF, ~1 life.
- Fixes: chase visible hostiles within 7 steps (farlook for peaceful),
  rest only with no hostile visible and with `8s`, dungeon detected via
  Ctrl-O overview ("<- You are here" under "The Gnomish Mines" header),
  log the colour of every '>' seen.

## Life 2 - seed 102 (run 5)

- Dove fast: D6 by T833 but XL3, AC6. Never saw a second '>' on D2-D4
  (D4 "exhausted" with only 97 reachable squares: doors/boulders). Died on
  D6 at T931: "killed by a rothe" (HP 7/28 -> 0 in one turn of three
  attacks; 7 HP is above the 1/7 prayer threshold). SELF (diving too fast
  for XL3, no escape plan), 1 life.
- GAME: branch stairs are only drawn yellow after you have used them
  (`known_branch_stairs`, display.c), so the Mines '>' cannot be told apart
  before going down. Use Ctrl-O overview after arriving instead.
- Changes: Elbereth in the dust when HP < 50% with a hostile near (not for
  '@'), rest on it with `ms`; explore each level fully (or 600 turns)
  before descending until T3300; on D2-4 try every '>' (come back up if a
  '>' led to the Dungeons of Doom and another '>' is known); Minetown
  levels (mines level 3-4) explored until `#chronicle` says "reached Mine
  Town"; Sokoban detour on D6-10 if a second '<' is known.

## Life 3 - seed 103 (run 6)

- Explored D1-D4 fully (XL only 2 by T726: early levels give little XP).
  D4's second '>' was the Mines; overview detection worked ("ENTERED MINES"
  at D5). Died 13 turns later at T755, "killed by a crossbow bolt" from a
  gnome lord: HP 21 -> 6 in 11 turns, engraved Elbereth (which made it flee
  - and fleeing gnome lords still shoot). GAME+SELF: Elbereth does nothing
  against missiles; 1 life.
- Changes: escape up the arrival staircase when HP < 50% and it is within
  6 steps, rest upstairs to 85%, come back down; Elbereth only against
  adjacent melee non-@; otherwise charge visible hostiles; in the Mines
  keep exploring (instead of diving) while XL < Dlvl-1.

## Life 4 - seed 104 (run 7)

- D1, D2 explored by T338; D3 has only two small rooms reachable and the
  way on is hidden. My search-spot chooser only picked squares with >= 3
  unknown neighbours (corridor squares), searched each 30 turns, then said
  "nothing to search" and rested in place for ~4,100 turns. Prayer fixed
  hunger four times (timeout ~1000 between prayers was enough: "well-pleased"
  each time). Escape-up worked once. Ended at the cap: T4998, Dlvl 3, XL4.
  SELF, 1 whole life (~4,100 turns).
- Fix: search spots = any reachable square next to something solid, scored
  by unknown squares within 3, dead-end corridors first; when every spot has
  had its quota, raise the quota and go round again (never give up).

## Life 5 - seed 105 (run 8)

- D1-D3 fine, D4 explored by T978, then stuck until the cap (T4999, Dlvl 4,
  XL3). A floating eye ('e', which my planner treats as a wall and never
  melees) sat in the corridor next to the hero; with a hostile adjacent the
  game refuses `s` without using time, so every "search" did nothing and my
  quota counter climbed to its limit, then the bot "rested" (also refused)
  for 1,600 turns. 4 prayers for hunger all worked. GAME+SELF, 1 whole
  life (~4,000 turns). The CLAUDE.md warning about `s` next to a hostile
  was there; I excluded 'e' from "hostile" but the game does not.
- Fixes: throw the dagger at an adjacent 'e' (and pick daggers back up);
  if a counted search reports took_time False, force `ms`; the run now
  stops with "stuck" after 1,300 turns on one level so I can look before
  a whole life is wasted.

## Life 6 - seed 106 (runs 9-12)

- Run 9: stuck 1,300 turns on D3 (stopped by the new "stuck" stop).
  Run 10 (25-step trace): oscillating between a dead-end corridor square
  and its neighbour: the dead-end bonus tested `rows[y][x] == "#"`, and the
  hero's own square shows '@'. Same class of bug as life 1. SELF, 2 runs,
  ~1,300 turns.
- Run 11: fixed; D4 at T1817. Two 'e' next to the corridor junction and
  the dagger already thrown on D2 (never recovered) -> my oscillation
  detector blacklisted the '>' itself; 1,000 turns lost. SELF/GAME, 1 run.
- Run 12: blacklist now expires every 200 turns and never holds a '>'.
  Reached D6 at T3761 (XL5) and died at T3827, "killed by a garter
  snake": a baby crocodile took HP 58 -> 4 through two Elbereths; prayer
  was still on cooldown because all prayers had gone on hunger (one food
  ration per life). Resting at HP 4 next to a hidden snake. GAME/SELF.
- Fixes: eat fresh corpses of a safe allow-list right after killing
  (keeps prayer for HP), escape-up radius 15 when HP < 40%.

## Life 7 - seed 107 (run 13)

- Best life so far. D1-D3 explored fully, D3's '>' was the Mines branch
  (entered at D4, T679). Corpse eating worked (lichens, gnomes). Escape-up
  saved the hero four times (once at HP 2/69). Mines levels 1-6 = D4-D9.
  Died on D9 at T3213, XL7: "killed by a killer bee" (a swarm; HP 79 ->
  19 -> 0; prayer had gone on hunger at T2993). Minetown not detected by
  my #chronicle poll (D6 was left after 101 turns). Hunger: two prayers
  for Weak.
- Changes: emergency (HP) prayer allowed 500 turns after the last prayer
  (110 for the first); hunger prayer still needs 1,000. Retry interrupted
  corpse meals. Print #chronicle once per character to check the parse.

## Life 8 - seed 108 (run 14)

- Not written down at the time (SELF); details lost.

## Life 9 - seed 109 (runs 15-16)

- Run 15: mypy failed (variable reuse), game untouched. SELF, 1 run.
- Run 16: D2's '>' was hidden; searched 440 turns, then at XL1 (HP 6/16)
  engraved Elbereth six times in 16 turns next to a large kobold, lichen
  and grid bug while they kept hitting; died T680, D2, XL1, "killed by a
  large kobold". HP 6 is one above the prayer threshold (<=5). SELF:
  Elbereth at 16 max HP only gives free hits.
- Change: no Elbereth while max HP < 30; just fight.

## Life 10 - seed 110 (runs 17-19)

- Run 17: stuck 1,300 turns on D4 in one room: farlook said "food
  ration" at a square, the bot walked onto it, and there `obs.find('%')`
  no longer showed it (the hero hides it), so it walked away and back
  forever. Also picked "2 orange gems" as food. SELF, 2 runs (one 30-step
  trace), ~1,300 turns.
- Run 19: fixed. D5-D7, then on D7 a second '<' -> **entered Sokoban**
  (T3147, milestone), came straight back down; D8 at T3321. Walked into a
  throne room (Elvenqueen, bugbears, hobgoblins, gnomes, dwarves); prayed
  at HP 3/52 (worked), died the next turns. T3535, D8, XL5.
- Change: when 4+ hostiles are visible, route around them (radius 2
  blocked for exploration/stairs), do not chase, and escape upstairs from
  any distance when HP < 70%.

## Life 11 - seed 111 (runs 20-22)

- Run 20: stuck on D2 with '>' in view: two boulders in a row in the
  corridor; pushing "in vain" takes no time, and the stuck detector
  blacklisted the '>' (goal) but the planner never consulted the
  blacklist for stairs. Run 21: 30-step trace showed it. Run 22: the
  boulder square itself now goes on the blacklist and BFS avoids
  blacklisted squares. SELF, 2 runs, ~800 turns.
- Then D3 -> Mines at D4 (T1806), picked up ration, garlic, cookie, pear.
  Died T2249 on D4 (Mines 1), XL5: caught in a bear trap next to a rock
  piercer; HP 18 -> 7 (prayer needs <= 6 at 43 max), "ate" while it bit.
  GAME (bear trap) + SELF.
- Changes: no eating while a hostile is adjacent (unless Weak); "level
  exhausted" needs the frontier empty 4 times; a Mines level 3-4 with any
  door is Minetown: stay up to 900 turns or until #chronicle says
  "reached Mine Town".

## Life 12 - seed 112 (run 23)

- D2-D3 explored, D3's first '>' led to Doom D4: the come-back-up logic
  worked ("took main '>'; going back up") and the other '>' was the Mines
  (T618). Prayed at HP 4/34 on D4 (worked). Dove by the XL gate to D6
  (Mines 3) at XL4-5; long fight with dwarves/gnomes/an ape, Elbereth x8,
  died T1148, D6, XL5. SELF: Elbereth repeatedly re-engraved while hit.

### New plan (after life 12): dig down

- GAME (source, makemon.c m_initweap): a dwarf gets a pick-axe with
  prob 3/4*1/3 and a dwarvish mattock 1/4*1/2 (about 37% carry a digging
  tool); minefill.lua places 2-3 dwarves per Mines level. Applying a
  pick-axe with direction '>' digs a hole and drops you a level in ~15
  turns, landing on a random square.
- So: go to the Mines, kill dwarves, loot the kill square for a pick-axe
  or mattock (`,` menu, select only the tool), climb back out to the
  Dungeons of Doom by the known up stairs, then dig down every level
  (not near a shopkeeper; mattock needs the shield off). The depth table
  stops at Dlvl 15 (0.309) and Medusa's level (~21-24) is a milestone.

## Life 13 - seed 113 (run 24)

- First dig-plan run. Farlook on any '(' reads "(  a useful item
  (pick-axe, key, lamp...) (a chest)": the class description itself
  contains "pick-axe", so my test matched every tool. The bot walked into
  a shop and picked up a chest, key, lamp, looking glass and candles
  (unpaid), became Stressed, and a fox and a grid bug killed it at T409,
  D2, XL1 ("You don't have enough stamina to move"). The shopkeeper took
  everything. SELF, 1 life. INTERFACE-ish: farlook text mixes the class
  description with the object name.
- Fix: read only the last "(...)" of the farlook text; check `:` before
  `,` and only pick up when the square really has a pick-axe/mattock not
  for sale.

## Life 14 - seed 114 (runs 25-26)

- Run 25: stuck in a shop: the bot had picked up food for sale (farlook
  said "food ration" in a shop) and the shopkeeper stood in the doorway.
  SELF, 1 run, ~1,000 turns.
- Run 26: dropped the unpaid items (new `drop_unpaid`, also run at the
  start of every run), left. No Mines branch found on D2-D4, so main
  dungeon. Crowds of 13-16 hostiles on D5/D6 -> escape-up four times,
  worked. D9 at T3514 (XL6). Hunger prayer at T3693, then a snake and a
  rock mole took HP 54 -> 4; Elbereth x4; died T3746, D9, XL6, "killed by
  a rock mole". Hunger again cost the emergency prayer (GAME/SELF).
- Changes: much larger safe-corpse list; hunger prayer at Weak waits 1,000
  turns unless HP >= 80%.

## Life 15 - seed 115 (runs 27-28)

- Run 27: Mines at D4 (T622). A hole was farlooked ("found hole"); the
  bot walked onto it without falling, and then, standing on its target,
  did nothing for 7,000 steps (it never pressed '>' on traps). SELF, 1 run
  (no turns lost: no time passed).
- Run 28: press '>' on a known hole/trap door. Fell to D5 into 4 gnomes,
  prayed at HP 5/28 (worked), died 80 turns later at T819, D5, XL4,
  "killed by a gnome" (aklys) at HP 3 while resting on an Elbereth that
  the gnome ignored.
- Changes: after engraving, read the square with `:` and only trust the
  Elbereth if the text says "Elbereth" in quotes; otherwise fight for 15
  turns. Loot the kill square of dwarves/orcs/hobbits and farlook '['
  items: pick up and wear (W) iron shoes, hard hats, orcish helms and
  named body armour into empty slots (Valkyries start with only a small
  shield: AC6).

## Life 16 - seed 116 (runs 29-30)

- Armour works: leather armor + orcish helm on D1 (AC4->3), iron shoes from
  a dwarf on Mines 1 (AC1). Mines entered at D5 (T1166); reached D8 (Mines
  4) at T1959 and **looted a pick-axe** from a dwarf (T1998). Climbed out by
  the known '<' of each Mines level (D8->D4 in 120 turns).
- Run 29 ended in a loop: back on D4 the hero stands on the Mines '>',
  digging is refused ("The stairs are too hard to dig in"), and the normal
  stair logic took that '>' back into the Mines. SELF, 1 run, ~15 turns.
- Run 30: remember the Mines '>' and never take it again; step off stairs
  before digging. Dug D4->D5->D6->D7 at ~27 turns a level. D7 was the
  Oracle level; landed by a wolf pack, Elbereth x2, HP 35 -> 1, prayed
  (worked), died 4 turns later at T2248, Dlvl 7 (deepest 8), XL5.
- GAME (source, dig.c/trap.c): digging a pit or hole does not delete an
  engraving. Change: in dig mode engrave Elbereth (checked with `:`) on
  arrival, then dig without stopping to fight: falling through the hole
  also leaves the adjacent monsters behind.

## Life 17 - seed 117 (run 31)

- 1,400 turns to find the Mines branch (D4's first '>' led to Doom D5,
  came back up, took the other). Entered the Mines at XL2-3, AC6 (no
  armour found). A gnome king and friends: HP 33 -> 3 in 11 turns, prayer,
  12 -> 2; the Elbereth came out as "Eqbereth". Died T1442, D5, XL3.
- GAME (source, engrave.c): each character written in the dust has a 1/25
  chance of a typo (~28% for "Elbereth"), and being hit wipes dust
  engravings (u_wipe_engr). The check-with-`:` caught it.
- Change: when standing on the arrival '<' with hostiles within 7, wait
  there (up to 25 turns) and fight on the stairs, so an escape up is one
  key away. The arrival square is now recorded as an up staircase (the '@'
  hides it).

## Life 18 - seed 118 (run 32)

- Orcish helm on D2 (AC5). Mines at D4 (T661) at XL2; chased gnomes along
  a corridor away from the stairs, HP 37 -> 4, prayer, swarmed by a gnome
  lord + 4 gnomes; died T724, D4, XL3. Fifth Mines-level-1/2 death at XL<=3
  (lives 1, 3, 15, 17, 18). Main-dungeon-only lives averaged ~D7.
- Change: if a '>' leads into the Mines while XL < 5, go straight back up
  and treat the main dungeon as the route (a pick-axe can still come from
  a main-dungeon dwarf). Dive (stop full exploration) from T3000.

## Life 19 - seed 119 (runs 33-34)

- Chain mail on D1 (AC1), orcish helm D4 (AC0), low boots later. Run 33
  stuck: the go() stuck detector blacklisted the '>' itself (and BFS now
  skips blacklisted squares). SELF, 1 run, ~400 turns. Fixed: stairs are
  never blacklisted.
- Run 34: D6, D7 -> **Sokoban entered** (T3423), D8 at T3954 (XL7). Died
  T4261, D8, XL7, to Woodland-elves (prayer at HP 3/82 worked once).
  AC went from 0 to 10 near the end (armour lost/destroyed?). XL6 rung
  reached.
- Added: pick up gold within 10 steps until $60; farlook '@' for the
  Oracle and #chat with her ("minor consultation" -> y) for the Oracle
  rung.

## Life 20 - seed 120 (runs 35-36)

- Gold pickup works ($62 by D6) but the Oracle never came into view.
  Ring mail D3, low boots D5 (AC2). D9 at T2267 (XL6) - fast.
- Bug: a fall had recorded the landing square as D9's "arrival", so the
  real '<' looked like a second up staircase -> "going up to Sokoban?" ->
  D8 -> back down -> up ... ~300 one-turn round trips (SELF, 1 run,
  ~300 turns). Also the old code recorded the landing square of an
  unexpected trap-door fall as an up staircase (fixed: only after
  pressing '>' on stairs).
- Died T2988 on D8 (deepest 9), XL7, "killed by a Mordor orc" (ape + orc
  pack). XL6 rung reached.
- Fix: a '<' that leads back to the Dungeons of Doom is remembered as "not
  Sokoban" and the bot steps straight back down.

## Life 21 - seed 121 (runs 37-39)

- Mines gate worked (back up at XL3). D4 had no reachable '>' after 1,200
  turns (boulders), so a new fallback "stuck in Doom: forcing the Mines
  route" climbed to D3 and took the Mines '>'. Run 38 ended early on my
  own "stuck" stop (it counted from the first visit, not this visit; SELF,
  1 run). On Mines 1 the first dwarf kill dropped **iron shoes and a
  pick-axe** (T2326). Climbed out, dug D3 -> D7 in 110 turns.
- Died digging on D7 at T2469, XL5: killer bees + gnome king while the bot
  kept digging and never fought back or rested (HP 47 -> 0).
- Change (dig mode): fight adjacent hostiles first unless HP < 30% and the
  hole is 6+ turns along; with nothing adjacent and HP < 70%, engrave
  Elbereth and rest before digging on (until T4500).

## Life 22 - seed 122 (runs 40-41)

- Not written down at the time (SELF); details lost. It led to the
  first floating-eye melee rule (see life 28).

## Life 23 - seed 123 (runs 42-44)

- Run 42: mypy error (reused variable name), not played. SELF, 1 run.
- Run 43: greased ring mail D2 (AC3). Explored into a ring shop with two
  floating eyes inside; the shopkeeper stood on the square inside the
  door and my BFS never planned through monsters, so both '>' were
  "unreachable"; stuck 1,100 turns. Fixed: BFS plans through monsters;
  a peaceful one on the path is waited out.
- Run 44: then "meleeing blocking gas spore" (I had allowed gas spores
  too: explosion), a wererat turned the hero into a rat (armour burst,
  AC10, prayed back to human form), died in the shop to a hobgoblin and
  wererat. T2953, D2, XL4. SELF, 1 life.
- Changes: never melee gas spores; on "Welcome to ...!" step straight back
  out and never enter that square again (shops only cost lives).

## Life 24 - seed 124 (runs 45-46)

- Chain mail on D1 (AC1). Mines gate sent it back up at XL2. D5 was the
  Oracle level: **consulted the Oracle** (T1067, paid 50 of $54 picked up
  on the way) - milestone.
- Then stuck ~3,000 turns on D5 between two floating eyes in a corridor
  ('>' known, "unreachable"); my 30-tick eye rule never fired (unclear
  why); 3 prayers for hunger; climbed to D3 in the forced-Mines route
  and fainted from hunger with no food: died T4721, D3 (deepest 5), XL6.
  GAME+SELF, 1 life. Rungs: Oracle, XL6.
- Change: if a known '>' is unreachable, plan again with 'e' squares
  passable; on the path, a floating eye is meleed when HP >= 90% and no
  other hostile is in view, otherwise wait a turn.

## Life 25 - seed 125 (run 47)

- Mines gate at XL2; D4 had a shop (stepped back out, worked) and a
  blocking floating eye (meleed it); "stuck in Doom: forcing the Mines
  route" climbed D4 -> D2 and entered the Mines at D3 (T1690, XL3).
  Survived to Mines 4 = D6 = **Minetown** ("MINETOWN REACHED" from
  #chronicle at T2427) and XL6 (rung). Then the watch turned hostile
  ("The watchman starts to attack you" during the prayer) - most likely
  my locked-door kicking (kicking doors in town angers the watch). Died
  T2590, D6, XL6.
- Change: never kick doors in the Mines.

## Life 26 - seed 126 (run 48)

- Mines gate at XL3 -> main dungeon. Shop entrance avoided (and the armour
  inside it ignored). D8 at T1725 with XL5 (levels were small and got
  "exhausted" fast). Died T1883 on D8, XL5 (pony/horse + others; prayer at
  HP 4/39 worked once).
- Change: in the main dungeon, when XL < Dlvl-1, stay at least 500 turns
  on a level (until T3000) before descending.

## Life 27 - seed 127 (run 49)

- Main dungeon (Mines gate at XL2). A werejackal bite on D4 (prayer at HP
  5/21 worked); on D6 the lycanthropy turned the hero into a jackal
  (armour lost, AC10), prayed again 728 turns after the first: "You feel
  that Tyr is displeased" (timeout not yet low enough). Died T1827 on D5
  (deepest 6), XL4, Weak, no food. GAME, 1 life.
- Change: Mines gate lowered to XL4 (a pick-axe only comes from dwarves,
  mostly in the Mines).

## Life 28 - seed 128 (run 50)

- Splint mail on D4 (AC0). Meleed a blocking floating eye at XL2; the
  second time it survived the hit and paralysed the hero; a grid bug
  nibbled her to death while helpless. T1228, D4, XL2. SELF (my eye
  rule from life 22), 1 life.
- Change: no floating-eye melee below XL9 (effectively never); wait for it
  to drift away instead.

## Life 29 - seed 129 (run 51)

- Orcish helm + scale mail on D2 (AC1). Mines gate at XL1. Prayer at HP
  2/27 on D4 (worked). D5 at T1308; a small mimic in a room full of '('
  took HP 44 -> 0; the Elbereth came out "ElberOeh" and the 15-turn
  cooldown meant no retry. Died T1419, D5, XL5.
- Changes: retry a misspelled Elbereth once at once; when every adjacent
  hostile is a known slow monster (mimic, zombie, jelly, mold, dwarf,
  gnome, ...), step to a square not adjacent to any hostile instead of
  trading hits.

## Life 30 - seed 130 (run 52)

- Orcish chain mail D1 (AC2). Mines gate at XL2. Shops avoided twice. D7
  at T2175 (XL5). A water nymph stole armour (AC rose to 10). Gold golem +
  giant beetle: Elbereth at HP16, prayer at HP 1 (worked), died at once.
  T2691, D7, XL5.
- Change: escape to the nearest known up staircase (any, not only the
  arrival one), from up to 25 steps when HP < 40%.

## Life 31 - seed 131 (run 53)

- Fortune cookie D1, elven mithril-coat from a hobbit on D3 (AC2). Prayer at
  HP 4/16 on D3 (worked). D4 at T610; HP 28 -> 12 within 18 turns of
  arriving next to a door at the west of the arrival corridor, then ESCAPE
  UP; on arrival upstairs "Siverek zaps a wand of striking!" and she died.
  Killed by a wand (angry shopkeeper), T628, D3 (deepest 4), XL2.
  Cause of the anger unknown (no pick, no kicking in the Dungeons is still
  allowed: likely a door kick or an F-attack into the shop). GAME/SELF,
  1 life.
- Change after life 31: never kick a locked door on a level where
  "Closed for inventory" was printed.

## Life 32 - seed 132 (runs 54-55)

- Mines gate held until XL4 (T1874). Mines 3-4, MINETOWN REACHED T2971 at
  XL6; dwarvish iron helm (AC -1 per wear message, status later showed
  AC10: armour lost somewhere, not traced). Stayed on Minetown until
  T4800 (level exhausted T4140, then wandering); four shops correctly
  avoided. Hunger prayer at Weak T4509 (worked). A wererat bite gave
  lycanthropy: at T4819 she turned into a rat (HP 9/9, XL shown None) and
  went down to M6; back in human form a gnome lord band took her to
  HP19, ESCAPE UP to M5, then a giant beetle and a giant ant killed her.
  Killed by a giant ant, T4979, M6 deepest, XL7. Hunger: yes (prayer).
- Rungs: XL6, Minetown. Best life so far by rungs.
- Lesson: GAME - lycanthropy is not handled (should pray when "You feel
  feverish"); SELF - spent ~1800 turns on Minetown after exhausting it
  instead of going down earlier.
- Change after life 32: pray (when an emergency prayer is allowed) after
  "You feel feverish" (lycanthropy).

## Life 33 - seed 133 (runs 56-57)

- Bronze plate mail on D1 (AC0), orcish helm, iron shoes (AC-3). Mines from
  D4 at XL4 (T1448). M6 stayed ~1600 turns (run 56 stopped "stuck"). M7 =
  MINETOWN at T3234. From T3000 the dive rule took over: M8..M13 in 650
  turns (T3884) = MINES' END, Dlvl 13 at XL7. There a vampire drained her
  to XL5 (prayer at HP6 worked), then mummies (human, gnome, ettin) and a
  xan; Elbereth twice typo'd; out of prayer; died T4238.
  Killed by an ettin mummy, T4238, D13 deepest, XL7 (XL6 at death).
  Hunger: no.
- Rungs: XL6, Minetown, Mines' End; depth 13 is the best of all lives.
- Lesson: the late dive works better than slow exploration once AC is
  good. Mines' End is full of undead that ignore nothing.
- Change after life 33: dive from T2500 instead of T3000.

## Life 34 - seed 134 (runs 58-60)

- Prayer at HP5 T233 on D1; orcish helm. The D1 '>' (69,17) sits in a
  tiny room whose only way in (column 68) is a squeaky board (68,17) and a
  teleportation trap (68,18). Known traps are not walkable in my BFS, so
  the bot never went down; run 58 stopped "stuck" at T1302. Then
  "traps walkable" after 900 turns: the route went through the teleport
  trap, which threw her somewhere random on D1, forever. The whole life
  on D1. Three hunger prayers. Cap at T5007, D1, XL4. Hunger: yes
  (prayers at Weak, all worked).
- SELF, 3 runs and ~4700 turns: the worst single time sink of the series.
  The game's own travel also refused (it avoids traps) - "stopped".
- Change: after 900 turns on an exhausted level with a known '>', traps
  are walkable except teleportation traps and magic portals (farlook
  text kept per trap).

## Life 35 - seed 135 (run 61)

- Steady descent D2..D6 by T1627 (XL4); ENTERED SOKOBAN at T1652 (the
  detour). Prayer at HP2 T2101. D7 T2178, D8 T2673, D9 T3245. Hunger
  prayers at Fainting T3097 and T3984 (no food carried). Six turns after
  the second hunger prayer a large cat took her from 45 to 4; Elbereth
  (cats respect it, but she kept fighting/it was scuffed) and no prayer
  left. Killed by a large cat, T4048, D9, XL6. Hunger: yes, it used up
  the prayer that would have saved her. GAME/SELF.

## Life 36 - seed 136 (run 62)

- Orcish helm, low boots, studded leather (AC2). D6 at T1744 (XL4); stuck
  there and walked back up to D2 at T2683 for the Mines (forced-Mines
  fallback). M3/M4: four ESCAPE UPs from gnome/dwarf groups; max HP fell
  47 -> 36 -> 28 (unexplained; maybe poison from gnome lords' arrows),
  prayer at HP4 T3019. M5 = MINETOWN at T3314 (XL6), a gnome band at the
  arrival stairs; "retreat from slow" from a gnome lord with arrows did
  not help. Killed by a gnome, T3372, D6 deepest, XL6. Hunger: no.
- Rungs: XL6, Minetown.

## Life 37 - seed 137 (run 63)

- Steady main-dungeon descent: D7 T2066, D9 T2585 (prayer HP2 vs soldier
  ants), D10 T2711 at XL5. From T3170 a D10 stair dance: five ESCAPE UPs
  to D9 and back (each time HP fell 20-30 in a few turns at the D10
  arrival stairs). Prayer at HP7 T3539. A werejackal gave lycanthropy at
  T4309 ("feverish" seen, prayed at once - the new rule - "You feel purified"). Alive at the cap
  T4993: D10, XL7. Abandoned. Hunger: no.
- Score: D10 (0.126) is the second best depth.

## Life 38 - seed 138 (run 64)

- D7 at T2117 (XL4): the D6/D7 stair dance (five ESCAPE UPs, prayer at
  HP7 T2209). Lycanthropy at T2872; the new rule prayed at once (667
  turns after the last prayer, allowed as an "emergency"). D8 at T2911; a
  rothe corpse was "Rotten" (confused), then a snake's poison bites took
  her from 41 with no prayer left. Killed by a snake, T2944, D8, XL5.
  Hunger: no.
- Change: the lycanthropy prayer now waits for the full 1000-turn gap
  (lycanthropy is slow; the emergency prayer is worth more).

## Life 39 - seed 139 (runs 65-66)

- D3 at T486 (XL2). A floating eye sat in the corridor next to the hero;
  the only route west went past it (a boulder beside it). The dagger
  throw (T729) missed and the eye never moved; no '>' was ever found
  (level "exhausted", the frontier behind the eye). 4200 turns on D3:
  ate every corpse, then four hunger prayers (T2508 ok, T3361
  "displeased", T3820 "Thou hast angered me", T4296 lost a level).
  Died of starvation, T4716, D3, XL2 (XL1 at death). Hunger: yes, the
  cause of death. SELF: the "no eye melee below XL9" rule from life 28
  and too-short hunger prayer gaps (450 at Fainting).
- Change: melee a blocking floating eye after 300 waits on a level when
  nothing else hostile is in view.

## Life 40 - seed 140 (run 67)

- High boots on D3 (AC1). D7 at T1756; ORACLE consulted T2095 ($29... the
  minor consultation went through). D10 at T2783 (XL5); prayer at HP7.
  From T3040 the D9/D10 stair dance: nine ESCAPE UPs, each time 20-40 HP
  lost within 4 turns of arriving on D10 (something strong waits at the
  D10 up stairs; never identified). Alive at cap T4992: D10, XL6.
  Abandoned. Hunger: no.
- Rungs: XL6, Oracle; depth 10.
- Lesson (not acted on, out of runs): after 2 failed returns to the same
  stairs, the bot should explore for another way down (or wait much
  longer upstairs) instead of re-entering at the same spot.

## Series summary (lives 31-40, runs 53-67)

- Total runs 67. Best lives: 33 (Mines' End, D13, Minetown, XL7), 37 and
  40 (D10), 32 and 36 (Minetown, XL6-7).
