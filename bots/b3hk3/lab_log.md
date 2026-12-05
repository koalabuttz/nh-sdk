# b3hk3 lab log

Notes from each session: what you tried, what happened, what to try next.
Record what burned time, so the SDK and the knowledge base can improve.

## Session 1

- Goal:
- Observations:
- Next:

## Playtest (seed 101 onward)

R1-R4 (chargen, seed 101, SELF/INTERFACE): menu rows are lowercase in this
menu ("human", "female" missing: gender is forced). Matched row text by lower
case. Cost: 4 runs (one type-check failure, two wrong menu guesses). The
type check failure was SELF (Optional `game.last` not narrowed).

R5: character created, lawful human female Valkyrie, seed 101, Dlvl 1.

R6 (explore v1, SELF): travel onto a closed door fails ("That door is closed"),
and the travel prompt repeats. Fix: stand beside door, then step into it.
Vapor cloud prompt ("Step into that vapor cloud?") is a question, cancelled
and looped; cloud drawn as '#', same as corridor. Fix: cancel and wait.

R7, R8 (explore v2/v3, SELF/INTERFACE): BFS over my own passability treated
open doors ('-' '|' drawn in door colour) as walls, so rooms behind an open
door were never reached and the level was declared "explored". Fix: pick the
nearest frontier cell and let the game's `travel` find the path. Cost: 2 runs.

R9: Dlvl 1 explored, descended at turn 1208, Dlvl 2 at turn 1234. Step budget
(400 actions) ended the run mid-level. Raised to 1500 actions per run.

R10 (seed 101 life 1 ENDS): Dlvl 3, turn 1595, DIED to gnome crossbow fire
while asleep in a sleeping-gas cloud and Weak from hunger.
- SELF (about 1 run lost, and the death): the Hungry branch set a 150-turn
  no-food timer and that timer also blocked the Weak branch, so the prayer for
  hunger never fired. The food ration was eaten at turn 738; no corpse was
  eaten. Fix: prayer for Weak has its own timer and runs before eating.
- GAME: a sleeping-gas trap plus a gnome with a crossbow killed a 29 HP hero.
- The first character was started with `nhsdk start b3hk3 --seed 101`.

R11 (seed 102 life 2 ENDS): Dlvl 2, turn 1534, DIED of illness ("You die from
your illness", food poisoning from a tainted corpse). Hungry at death.
- SELF: the bot ate corpses from kills up to hundreds of turns old. Old corpses
  can be tainted and food poisoning is fatal unless prayed away. Fix: only eat
  corpses killed within the last 40 turns, and pray when a message says
  "sick".
- SELF (hidden by my own filters, probable): the death tail showed repeated
  "You do not owe Tuktoyaktuk anything" (the game's answer to `p`, pay). My
  pray() typed "pray" after '#' without checking that an extended-command
  prompt opened, so the letters p, r, a, y ran as commands. Fix: check for a
  LineNeed after '#' and cancel otherwise.
- Chargen now runs inside the play script (explore.py main calls chargen when
  the game is not at a command prompt). That saved one run per life.
- Life 2 was started with `nhsdk start b3hk3 --seed 102`.

R12 (seed 103 life 3, start): Dlvl 2 explored at turn 3227. Stairs were
under the hero on the map, so `find('>')` missed them. Fixed: always call
travel_to('>') (it finds the feature under the hero). Cost: 2 runs, about 1700
turns of wandering on Dlvl 2 (prayers for hunger at 2107 and 3115).
R13: shop trap: the hero stood in a shop door pressing 'l' with no time passing
for about 1500 iterations (a '+' spellbook on the shop floor was taken for a
door). Stall detector added. Cost: 1 run.
R14: Dlvl 3 reached turn 3941. "No down stairs" on Dlvl 3 because the round
room's exit is an open door drawn as a brown '|'. Frontier logic did not count
brown '|' and '-' as doors. Fixed by colour (open doors are brown, walls gray).
Prayer timer is now kept in bots/b3hk3/prayer_turn.txt between runs.
R15 (seed 103 life 3 ENDS): Dlvl 5, turn 5144, DIED: fainted from hunger,
then an iguana bit it while a gnomish wizard cast at it.
- SELF/GAME: starvation. Three prayers for hunger, one food ration eaten, no
  other food picked up (the script never picked food up and ate only corpses
  under 40 turns old).
- SELF: the hunger rule ignored "Fainting" when the prayer guard blocked
  praying (1000 turns since the last prayer). The bot ended up Fainted with no
  guard left.
- Fix attempted: eat fresh corpses (under 25 turns old) after any kill when not
  Satiated, so food comes from kills before the hunger status appears.

R16 (seed 104 life 4 ENDS): Dlvl 2, turn 568, DIED to giant rats (HP 27 max).
Not hungry at death.
- SELF: the fresh-corpse branch sat above the fight branch in main(), so the
  bot walked to and ate corpses while a giant rat bit it. Fight now comes
  before any food or corpse action.
- Also: the first fresh corpse at turn 48 was followed by a "sick" message and
  a prayer at turn 295 (the "sick" trigger caught a message I did not check
  further; the prayer used up the first prayer of that life).

R17 (seed 105, life 5 starts): the prayer timer file from seed 104 was not
reset. A fresh character at turn 1257 still thought it had prayed 962 turns
earlier and refused to pray while sick. Fixed: chargen resets the timer file.
R18 (seed 105 life 5 ENDS): Dlvl 2, turn 1265, DIED of illness.
- SELF: a fresh-corpse rule let the bot eat a corpse from an old kill on the
  same square ("It must have died too long ago to be safe to eat."), which
  made it deathly sick. The prayer that would have cured it was blocked by the
  stale timer above.
- Corpse rule now only applies when Hungry or Weak. Fresh kills are no longer
  eaten when merely not hungry.
- Second exploration pass added: when nothing is left to visit, the given-up
  cells are retried once before searching. Dlvl 2 on seed 105 had a closed door
  on the west wall of the top room that was never opened.

R19-R21 (seed 106 life 6, Dlvl 3): the level looked fully explored at turn 1111 and
the bot cycled between two squares for about 900 turns. Causes found from the
keys in transcript.jsonl (not from the script's own output, which my filters hid):
- Corridor squares next to solid rock stay ' ' forever, so every corridor cell
  counts as a frontier. Visiting one marks it done, then the reset cleared the
  set and the bot walked all corridors again. (SELF, design flaw)
- The dead-end search re-targeted every iteration when travel stopped midway,
  so it oscillated between a door and a corridor cell. (SELF)
Cost: about 3 runs and roughly 900 game turns (about 2 hunger prayers' worth).
Lesson for the SDK notes: travel reports `stopped` at doors and when monsters
come into view, and a caller that retargets on each call loops forever.
Fix: keep one dead-end target until reached, with a try cap.

R22 (seed 106 life 6 ENDS): Dlvl 3, turn 3027, DIED. The bot meleed a floating
eye (blue e) and was frozen by its gaze; a homunculus bit it to death.
- SELF: adjacent_hostiles() treated every letter as a fight target, including
  'e'. Now 'e' is never attacked. (GAME: the eye's passive gaze is the rule.)

R23-R25 (seed 107 life 7, Dlvl 1): the '>' was in view from turn 1634, yet the
bot spent 3300 turns on Dlvl 1. Causes:
- `travel_to('>')` stopped at a corridor square and the fallback `continue`d
  without any change; the stall guard reset every 20 iterations. (SELF)
- Goal targets that could not be reached (a boulder on the only corridor)
  cost six no-progress travels each before being dropped. Now one no_progress
  drops the goal and tries to push the boulder. (SELF; GAME for the boulder)
- Pushing a boulder along a corridor with travel moves a square per call and
  costs many turns. (GAME)
Cost: 3 runs and about 3300 game turns on one level.
Policy change: dive rule. Once '>' is known and XL >= dungeon level, travel
to it and descend (no more full exploration on every level).

R26-R28 (seed 107 life 7, Dlvl 1 still): The '>' was visible, but the game's
route to it ran through a boulder in a corridor. Each push moves the boulder
one square and stops travel, so `travel_to('>')` reported "stopped" every call.
The dive rule gave up after 40 tries and the explore loop then walked to far
goals that could not be reached. Waypoint travel to (30,3) routed through the
boulder too. Cost: 3 runs and about 2500 turns. (GAME for the boulder; SELF for
the retry logic.)
R29 (seed 107 life 7 ENDS): Dlvl 1, turn ~8040, DIED to a coyote. The manual
push script searched 3 turns at a time while a monster (a coyote, a monster
behind the boulder) came around and attacked. It never fought back.
- SELF: push_east.py did not check for adjacent foes before `count("s", 3)`.
Stop and note for the playtest: this life spent 7 runs and ~8000 turns on
Dlvl 1 and never went deeper.

R29 end-state: the coyote death closed the episode only after finish_death.py
answered the death questions (run 30). `nhsdk stop --abandon` did not close a
dead hero's session. The next `nhsdk start` refused with "already has a running
session" until that run. Cost: 1 run. (INTERFACE)
Life 8 starts with seed 108.

R30-R33 (seed 108 life 8): the dive rule worked: Dlvl 1 to 6 in about 1900 turns
(runs 31-32). Pick-up of food and the Elbereth fallback were added in run 33.
R33 (life 8 ENDS): Dlvl 6, turn 3501, DIED in melee with a pony and newts while
Weak. The last prayer was at turn 2648, so the 1000-turn guard blocked the
low-HP prayer at turn ~3400.
- SELF/GAME: a 1000-turn guard on emergency prayer is too strict when the hero
  is about to die. Hunger forced the prayer at 2648, which used up the window.
- SELF: no retreat or rest when HP fell. Resting (count s) costs game turns,
  not runs, so it is cheap for this playtest.

R34 (seed 109 life 9 ENDS): Dlvl 4, turn 1964, DIED of starvation (fainting
repeatedly, then killed while helpless).
- SELF: the "sick" trigger matched a message I did not check and spent the
  prayer at turn 1553. The hunger prayer then waited on the 1000-turn guard
  and could not fire before the hero starved. Fixed: "sick" now means "deathly
  sick" or "sickness"; a Fainting hero may pray after 300 turns.
- GAME: food. A Valkyrie has one food ration. Corpses were only eaten within
  25 turns of a kill, and no other food was found. Corpse window is now 45.
- Note: a death inside explore.py closes the episode cleanly (GameOver path);
  no extra finishing run is needed. Only a death during a hand-written script
  left the death questions pending.

R35-R37 (seed 110 life 10 ENDS): Dlvl 3 for about 5000 turns. The hero was
Weak and then prayed for hunger three times, and the explorer kept finding
nothing to visit. The level had a room full of monsters beyond a floating eye.
Death at turn 5930: standing on Elbereth and resting while a gnome lady shot
crossbow bolts. Gnomes with ranged attacks ignore Elbereth, and the rest
branch kept sitting still.
- SELF: resting under fire. Fixed: if HP falls with no adjacent foe, the
  hero now travels to the nearest visible monster and fights it, and Elbereth
  is off for 300 turns.
- SELF/GAME: the level's '>' was never found. The frontier logic treated the
  corridor leading to the monster room as done because the floating eye sat in
  it. Not fixed.

R38 (seed 111 life 11 ENDS): Dlvl 6, turn 2650, DIED fainted from hunger,
killed by an elf zombie while helpless. The prayer at turn 2448 was answered
with "Thou art arrogant, mortal ... relearn thy lessons" (XL loss) instead of
a fix. Cause not known: the timeout should have expired by turn 2448 for a
character that had never prayed. Possible negative Luck or alignment from an
earlier action (unverified). (GAME or SELF, unknown)
- Corpses: fresh kills (40 turns or less) are now eaten whenever not
  Satiated, not only when Hungry, to build a food buffer.

R39 (seed 112 life 12 ENDS): Dlvl 5, turn 1970, XL5, DIED to a gnome lord and
a dwarf queen (two-weapon fights in the open). The Dlvl 5 level had gnomes and
dwarves and no rooms, so it was probably the Gnomish Mines branch: the dive
rule took the first '>' it saw on Dlvl 2-4 (GAME: the mines stairs look the
same as the main stairs). Emergency prayer only fires below 1/7 HP (NetHack's
major-trouble threshold), and two hits from a dwarf queen went past it in one
turn. (SELF: no retreat to the up stairs.)

R40 (seed 113 life 13 ENDS): Dlvl 1, turn 238, DIED engulfed by a fog cloud. The
hero was searching (count s) and did not attack; no letter was adjacent to the
hero, so the foe logic saw nothing. (SELF: no rule for being engulfed.)
Fixed: when the messages say "engulfs you" or "barely breathe", attack.

R41-R43 (seed 114 life 14 ENDS): Dlvl 4 was already the Gnomish Mines (gnomes,
dwarves, a gnome king, kobolds, bugbears), and the dive rule went down to Dlvl 5
where a dart-throwing crowd killed the hero at turn 2406 (XL4, 42 max HP).
- INTERFACE: the RunawayLoop guard stopped the run at 500 actions with no time
  passing. The cause was `game.count("s", 1)` sent as "1s" during Elbereth
  resting; the game took no time for it. Replaced with a single `s`.
- GAME: the mines branch looks like any other stair. The dive rule cannot tell
  them apart. (Next time: check for gnome letters on arrival.)
- SELF: took the mines stairs by the dive rule. Eating a bugbear corpse in the
  middle of a fight (the fresh-corpse rule ran while foes were near) was also
  a mistake: the corpse branch runs after the fight branch only when no foe is
  adjacent, but ranged attackers were in view.

R44-R46 (seed 115 life 15 ENDS): Dlvl 6 was Minetown (watchmen, a shop). The
watch turned hostile (cause not known; I never attacked a watchman on purpose).
- INTERFACE: plain `s` is refused with a monster adjacent ("You already found a
  monster. Use 'm' prefix to force another search."), and the game takes no
  time for it, so the resting loop ran into RunawayLoop. Use `ms` when a foe is
  next to the hero.
- SELF: the low-HP prayer required a foe that was not peaceful. The watch was
  listed as peaceful earlier, so the prayer check missed them. The prayer timer
  was also still on from the earlier prayer in this life (run 44). Death at
  turn 1865.

R47 (seed 116 life 16 ENDS): Dlvl 3, turn 2714, starved (Starved, XL2). Food
again. The run's first lines (where the prayers would show) were cut by my
output filter, so I cannot say whether the hunger prayer fired. Lesson for the
SDK: the playtest needs a cheap way to read the explorer's own event log; my
grep filter hid the event lines twice.

R48 (seed 117 life 17 ENDS): Dlvl 2, turn 1182, DIED fainted from hunger, then
zapped by a grid bug while helpless. The starting food ration was never
eaten (no "ate at" line in the run output). eat() returned False after a
successful 'e' + letter, because it checked took_time, so the hunger path
kept sleeping for 150 turns. Fixed: eat() now returns True once a food letter
was chosen, and prints what the game said.

R49 (seed 118 life 18 ENDS): Dlvl 3, turn 1472, DIED at 5 HP while engraving
Elbereth next to a giant bat. Engraving takes a turn in which the monster
keeps hitting, and the prayer timer had been used at turn 1308.
- SELF: Elbereth when a foe is adjacent. Disabled; fight instead, and keep
  Elbereth only for resting with nothing adjacent (not used there either).
- Fresh-corpse eating worked this time (about 8 corpses eaten, one "Blecch!
  Rotten food!"). Food was not the cause of death on this life.

R50 (seed 119 life 19 ENDS): Dlvl 2, turn 2186, starved. The run printed nothing
between turn 199 and the death, so the hunger branch was either never reached or
saw no hunger. I could not tell which from the output. Added a status print
every 50 steps while hungry. Cause: unknown (SELF or INTERFACE, not diagnosed).

R51 (seed 120 life 20 ENDS): Dlvl 3, turn 2427, DIED to a goblin while the
script was searching ("You stop searching" repeated while "The goblin hits!").
- SELF: the `peaceful` set stored cells, not monsters. A monster I had once
  been asked to leave alone (Really attack?) was skipped later when a hostile
  one stood on the same cell. Fixed: the set is cleared every game turn.
- Also: prayers and food worked on this life (praying for hunger at 2261,
  corpses eaten, "Ecch - poisonous" once).

R52 (seed 121 life 21 ENDS): Dlvl 2, turn 1735, starved. The status prints show
WEAK at turn 1350 and FAINTING at 1453, and no hunger prayer fired. The
fight branch sits above the hunger branch and `continue`s every turn while an
adjacent monster is alive, so the hero fought something for a long time and
never reached the prayer. (SELF: order of branches.)
Fixed: the hunger prayer now sits before the fight branch.

R53-R54 (seed 122 life 22 ENDS): Dlvl 4, turn 3308, starved. A werejackal bite
made the hero a jackal for a while (status showed HD:2, then back to human).
The hunger prayer fired at 3063, only 300 turns after the one at 2759, under
the fainting exception I had added. The answer was "Tyr is displeased", so
nothing was fixed. The 300-turn exception is removed (back to 1000).
- SELF: the exception was a guess, not checked against the prayer timeout.

R55-R57 (seed 123 life 23 ENDS): Dlvl 6 (the Oracle level, turn 2899 on
arrival). The Oracle, a peaceful centaur, blocked the travel path for many
turns ("You stop. The Oracle is in the way!"), which cost turns and no runs.
Hunger prayer at turn 3365 (ok), then Fainting at 4276: the fainting guard was
set to 700 turns and prayed at 4276 ("well-pleased", hunger fixed). Death at
turn 4344 to Uruk-hai at XL6, 54 max HP, fighting in the open.
- SELF: fighting a pack in the open with no retreat rule. (Highest-value
  change for next time: retreat to the up stairs when two or more hostiles are
  adjacent and HP is under half.)

R58 (seed 124 life 24 ENDS): reached Dlvl 6 at turn 1730 (XL5), climbed back to
Dlvl 4 at turn 2134 (cause not checked: probably a trapdoor-style move or a
stair pick, unverified), then went down again and died on Dlvl 6 to a hell
hound and a black pudding (turn ~2550, XL5). The first low-HP prayer at 1532
worked. (GAME: a hell hound is out of depth at this level; SELF: no retreat.)

R59 (seed 125 life 25 ENDS): Dlvl 6 at turn 1255 (Minetown again: watchmen),
died at turn ~1420 to the watch after a low-HP prayer at 1410 used the timer.
Levels 3-5 had no rooms: the Mines branch is taken by the dive rule again.

R60 (seed 126 life 26): alive at the end of the playtest budget. Dlvl 6, turn
2615, XL5, HP 44/44, not hungry. Saved with `nhsdk stop b3hk3`.
Run count at the end: 60.
