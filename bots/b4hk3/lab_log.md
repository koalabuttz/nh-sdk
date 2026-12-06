# b4hk3 lab log

## Life 1: seed 101, human lawful female Valkyrie

- Created with bots/b4hk3/create.py (menus answered by exact row text). Runs so far: 3 for creation.
  - INTERFACE, 2 runs, ~0 turns: `game.select("Valkyrie")` matched the header row of the race menu
    ("Valkyrie <race> female <alignment>") and raised ChoiceError. Fixed by checking exact row text
    via `game.menu_rows()` before selecting. Also `game.screen()` does not show menu rows; you must
    read `game.menu_rows()` to know what a menu offers.
- play.py v1: travel to a frontier stopped on a "Step into that vapor cloud?" YnNeed. Added a
  generic YnNeed handler (vapor -> y, else n). 1 run.
- play.py v1 frontier: rock is drawn as blank, so every corridor cell counts as a frontier forever.
  Hero walked corridors for hundreds of turns. SELF, 2 runs, ~400 turns. Fixed with a visited set.
- SELF, 1 run, ~0 turns: eat loop did not break when there was no food ("You don't have anything
  to eat."), wasting 400 actions. Took no game time. Fixed with a no-food timestamp.
- GAME: the starting food ration was eaten at T735 (Hungry at T1130, no food left).
  Prayer at T1130 with Weak-or-Hungry-with-no-food-trouble: "You feel that Tyr is pleased.
  Your stomach feels content." Prayed again at T1981 (well-pleased). Prayer timeout was enough.
- INTERFACE: boulders drawn as backtick (`) block travel; travel returned no_progress, and the
  frontier logic then gave up on the far side of the level. Fallback: single step along own BFS.
- Dlvl 1 took ~1000 turns and ~5 runs to find '>' (the room with the stairs was behind boulders).
- Dlvl 2 -> 4 by T2727. XL 5, HP 27/45.
- Food: no food left in pack. Plan: eat corpses from kills (script handles "eat it" prompt when standing
  on a corpse).

## Life 1 ends: killed by a hill orc, T3012, Dlvl 4 (Gnomish Mines), XL 5, 36 max HP, 13 runs in

- Tombstone: "Agent, 0 Au, killed by a hill orc", "You died in The Gnomish Mines on dungeon level 4
  ... after 3012 moves."
- Hunger involved: yes. Food ration eaten T735; prayed T1130 (Weak) and T2785 (Weak). No food after T735.
- SELF (the death): I took a '>' on Dlvl 3 that led into the Gnomish Mines (Dlvl 4 was cave-like).
  As a human, gnomes/dwarves/orcs there are hostile, and a group of hill orcs surrounded the hero.
- SELF (the death): the "peaceful" ignore set held cells, not monsters. After a peaceful prompt, a
  hostile orc stepped into that cell and the script ignored it while it hit the hero from 36 to 1 HP.
  The script had no low-HP rule: it never prayed or retreated.
- SELF: play.py only descended on depth/XL rules and never checked which branch it was on.
- Run cost of this life: 13 runs including creation, roughly 3000 turns.

## Seed 102: closed before play (run 14, SELF)

- `nhsdk start b4hk3 --seed 102` left the game at the "Shall I pick" question. I then ran play.py,
  which has no character creation: it answered n, then cancelled the menus and the episode closed.
  Per the rules, the next seed is 103. Cost: 1 run, 0 turns. Lesson: run create.py after every start.
- play.py v2 (mines check, corpse eating, low-HP prayer, peaceful list cleared on damage) is untested
  until the next run.

## Seed 103: killed by a hobbit, T1131, Dlvl 2, XL 2, 24 max HP (runs 15-18)

- Tombstone: "Agent, 0 Au, killed by a hobbit", "You died in The Dungeons of Doom on dungeon level 2
  ... after 1131 moves."
- SELF: play.py kept exploring and attacking at HP 10/16 and then 6/24. It never rested. Its prayer rule
  (hp <= max/7 or hp < 6) did not cover 6/24, and even a prayer at 6 of 24 is not major trouble
  (NetHack: hp < 5 or hp*7 < max). No retreat logic.
- GAME: prayer only fixes HP when hp < 5 or hp*7 < max (source: src/pray.c, in_trouble). Not checked here.
- INTERFACE: `^o` (overview) text is in game.text() (a menu window), not in game.screen(full=True).
- Hunger: food ration eaten at T746 (Dlvl 2). Not yet hungry at death.
- The overview text was not printed in this run because the death came first; mines check still unverified.

## Seed 104: killed by a newt, T1119, Dlvl 1, XL 2, 20 max HP (runs 19-21)

- Tombstone: "Agent, 0 Au, killed by a newt", "You died in The Dungeons of Doom on dungeon level 1 ... after 1119 moves."
- SELF (the death): play.py's monster test was `ch.isalpha()`. A newt is drawn ':' (and eels ';', '@' humans,
  '&' demons, "'" golems). So a newt next to the hero was not a monster. The hero "rested" (count 's')
  while the newt bit it from 20 HP to 0 and the script never fought back.
- SELF: the dead-end search (count 's', 15 at corridor dead ends) found nothing on Dlvl 1 by T745, and the
  bot took a wide tour before dying.
- GAME/INTERFACE: the level's '>' was not found by travel-based exploration in ~300 turns; no explanation yet
  (boulders and dark parts were suspects). Not resolved.

## Seed 105: died of a tainted corpse, Dlvl 1, T4948, XL 4, 51 max HP (runs 22-25)

- Tombstone not captured (the episode closed with "You feel deathly sick. (It must have died too long
  ago to be safe to eat.)"). Food poisoning is the cause; it is the game's sickness, and only a prayer
  or a unicorn horn fixes it.
- SELF (the death): eat() answered y to "There is a ... corpse here; eat it?" for old corpses that
  were lying around, not ones the hero had just killed. Corpse age is not on the map.
- SELF (the stall, ~2500 turns on Dlvl 1): the '>' was under the hero, so obs.find('>') returned nothing
  while the hero stood on it, and the explore branch walked away from it again and again.
  Fixed by remembering stair positions per level.
- INTERFACE: the stairs glyph is hidden under the hero and under objects. travel_to(game, '>') finds
  stairs under objects (learnings/interface.md says so); it was not used until run 25.
- Prayers at T1937, T2977 and T3983 (all "well-pleased"). The food ration was eaten at T734 and T1051.

## Seed 106: killed on Dlvl 3 (main dungeon), T1915, XL 3, 41 max HP (runs 26-30)

- Cause: SELF. The script meleed an adjacent floating eye (blue 'e'). "You are frozen by the floating
  eye's gaze!" Then a wererat killed the paralysed hero ("You feel feverish": lycanthropy).
  Melee on a floating eye is fatal without free action; the script attacked any adjacent letter.
- Mines detection (overview, Ctrl-O, free) works: "Stairs down to The Gnomish Mines." appears under
  Dlvl 3 and "The Gnomish Mines:" heading with "<- You are here" on the Mines level. The first
  version of the check said "in mines" for any level once the heading existed; fixed by reading the
  heading above the "You are here" line.
- Dead-end search: the hero's own tile can be the dead end (it shows '@', not '#'). Fixed.
- INTERFACE: `... | head -30` cut the pipe while the script was still running; the game kept going
  unattended and died. Do not pipe nhsdk run into head.

## Seed 107 (in progress, Dlvl 5 at T2835, XL 5)

- Dlvl 5: the way on was a hidden corridor beyond an east door of a lit room. The autoexplore
  frontier logic did not see it; a 15-turn search at the door found it on the first try (run 40).
  INTERFACE/GAME: a door with rock behind it is a hidden corridor. The search fallback in play.py picked
  corridor cells far away first and cost ~25 search rounds (runs 38, ~400 turns) before it was tried.
- Floating eye rule added after seed 106 (never melee 'e').

## Seed 107 ends: killed by a werejackal, Dlvl 5, T2885, XL 5, 53 max HP (runs 32-41)

- Tombstone: "Agent, 0 Au, killed by a werejackal", "You died in The Dungeons of Doom on dungeon level 5
  ... after 2885 moves."
- Prayer at T2868 with HP low ("well-pleased", "You feel much better"), then death 17 turns later. The werejackal
  summoned jackals ("The werejackal summons help!"). The bot's peaceful-ignore set had a monster at (24,14)
  marked "peaceful" just before. SELF: ignoring an adjacent monster is wrong when it is a summoner/pack. AC went
  6 -> 10 during the fight (armour damage or removal), not checked.
- Hunger: ate the ration at T735 only; prayers at T1077, T1594, T2414, T2868 (all for hunger or HP).

## Seed 108 ends: killed by a black unicorn, Dlvl 8, T3338, XL 5, 53 max HP (runs 42-46)

- Tombstone: "Agent, 0 Au, killed by a black unicorn", "You died in The Dungeons of Doom on dungeon level 8 ... after 3338 moves."
- Hunger: ate the ration at T740 (twice: T740 and T744, the second eat was a fresh-looking item; not checked),
  prayers at T1233, T2070, T2885 (all hunger or HP).
- SELF: the bot declared the unicorn "peaceful" from a Really-attack prompt on another monster, then stopped
  attacking it while it hit the hero (the peaceful set is cleared on HP loss, but too late at 53 max HP).
  Unicorns keep out of reach and hit hard. No flee rule.
- Dlvl 1-8 in 3338 turns with ~5 prayers. Reached Dlvl 8 at XL 5, which is shallow for the depth.

## Seed 109 ends: killed on Dlvl 3, T1823, XL 2, 20 max HP (runs 47-50)

- Tombstone-equivalent: "You die..." after a coyote bit the hero in or beside a general store on Dlvl 3.
  "Akranes gratefully inherits all your possessions." (Akranes = the shopkeeper.) The bot had walked into the
  shop (the "You do not owe Akranes anything" line means it talked to the shopkeeper).
- SELF: play.py has no shop rule (never walk into a shop, never fight next to a shopkeeper). The 'n' then 's'
  wait for a peaceful blocker sent 's' while a question was open, and the run crashed with InvalidAction
  ("game refused {'yn': 115}: range") after the death. Harmless after the end, but the wait must check game.need.
- SELF: "explored" descends at any XL. On seed 109 the bot reached Dlvl 3 at XL 1, which is too early.

## Seed 110: alive at the end of the budget, Dlvl 3, T3598, XL 3, 27 max HP (runs 52-60)

- Stuck on Dlvl 3 for ~2000 turns: 101 reachable cells, no '>' found. A cave spider sat in the corridor and
  a web blocked the dead-end corridor at (33,5) (the bot answered "Really step into that web?" with n for
  several runs until the answer was changed to y). Searches at (25,8) and the dead end found nothing by T3598.
- SELF: the hidden-passage search picks cells by unknown-area score and spreads its searches over several
  corridor cells. It did not finish the job within budget.
- Hunger: ate the ration at T746, prayed at T1633, T3320 (hunger or HP).
