# Staying alive early: what bots kept relearning

Entries are dated. "Played" means seen in a live game through NH-SDK (the
third and fourth agent playtests are batches 3 and 4, 2026-12-05 and
2026-12-06, human lawful female Valkyrie, seeds 101 and up); "source" means
read in this repository's NetHack source, with the place to check. Every
fact here cost bots in those batches at least one life before they found it.

## The Valkyrie's starting kit (played 2026-12-06, seed 101)

- `inventory(game)` at turn 1:

  ```text
  a - a +1 spear (weapon in right hand)
  b - a +0 dagger (alternate weapon; not wielded)
  c - an uncursed +3 small shield (being worn)
  d - an uncursed food ration
  ```

  The hand can be left or right. The food is one ration, or two about one
  game in six: the kit asks for one and new food objects come in pairs one
  time in six (`src/u_init.c` `Valkyrie`, `src/mkobj.c` `mksobj`; seen in
  unseeded test games 2026-12-06). One Valkyrie in six also gets an oil
  lamp. Bots in both batches wrote that the Valkyrie starts with no food;
  that is wrong.

## Hunger (source, `src/eat.c` `newuhs`; played in both batches)

- A new character starts with 900 nutrition and burns about 1 a turn (more
  with regeneration, some rings and amulets). The status shows `Hungry` at
  150 or less, `Weak` at 50 or less, then `Fainting`; fainting heroes
  starve. So a character that never eats is Hungry around turn 750 and Weak
  around turn 850.
- A food ration is 800 nutrition and takes several turns to eat; an
  attack interrupts it ("You stop eating."), and eating it again resumes
  the partly eaten ration.
- Hunger was in 28 of 103 deaths in batch 3 and 21 of 65 in batch 4.

## Prayer fixes Weak, not Hungry (source, `src/pray.c` `pleased`, 2026-12-06)

- Weak or Fainting is major trouble; Hungry is only minor trouble.
- Away from an altar, a god with Luck 0 fixes major trouble only: the roll
  (`action = 1 + rn2(Luck + 2)`, capped at 3 off an altar) reaches the case
  that fixes minor trouble only with Luck 1 or more. With an alignment
  record below 4 (a Valkyrie starts at 0) only major trouble is ever fixed.
  So praying while merely Hungry spends the prayer and leaves you Hungry.
  Batch 4 bots saw exactly this. Wait for Weak.
- Timing: see `prayer.md`. After a heard prayer the timeout is reset to
  `rnz(350)`, which is usually a few hundred turns but has a long tail:
  batch 4 bots got "You feel that Tyr is displeased." at gaps of 1,013 and
  1,064 turns since the last good prayer. Do not treat 1,000 turns as safe.

## The Gnomish Mines (source, `dat/dungeon.lua`; played in both batches)

- The Mines branch from a level between Dlvl 2 and 4: that level has a
  second down staircase, and nothing on the map says which is which. The
  overview says so: `^O` (or `#overview`) names "The Gnomish Mines" once you
  have seen the branch stairs or entered them. It is a menu that only
  displays; `game.screen()` shows its rows (since 2026-12-06) and
  `game.text()` reads them.
- Mines levels are one irregular cave with no rooms or doors, full of
  gnomes, dwarves and hill orcs. For a human Valkyrie most are hostile, and
  dwarves with mattocks hit hard. Six batch 4 deaths and nine batch 3 deaths
  were in the Mines. The main dungeon continues down the other staircase.

## Doors (source, `src/hack.c` `test_move`, `src/lock.c`; played 2026-12-06)

- An open door is drawn `|` or `-`, like a wall; an empty or broken doorway
  `.`, like floor. Only colour (brown for open doors) and, since 2026-12-06,
  `Fact.DOOR` tell them apart.
- You cannot move diagonally into or out of a doorway that has a door, open
  or not ("You can't move diagonally out of an intact doorway."; the
  message only shows with `mention_walls`, so usually the move just fails
  with no message and no time). An empty or broken doorway allows it.
- Travel and running never open doors; walking into a closed door with a
  direction key opens it ("The door opens."). "The door resists!" means it
  is stuck: try again. "This door is locked." needs a kick (`^D` then the
  direction), an unlocking tool, or another way round.

## Monsters

- Never melee a floating eye (blue `e`) unless you are blind or have free
  action: its passive gaze paralyses you for a long time, and anything that
  comes along kills you (source, `src/uhitm.c` `passive`; batch 3 and 4
  deaths). Throw things at it or walk round it.
- A fleeing monster still attacks when its move leaves it next to you, for
  example when it is cornered (source, `src/monmove.c` `dochug`: fleeing
  does not stop the attack phase; batch 4 bots assumed it would).
- A bite from a werejackal or wererat (`@` or `d`/`r` named "were...") can
  give lycanthropy: "You feel feverish." Later you turn into the animal,
  dropping your weapon and breaking out of armour (source,
  `src/uhitm.c`, `src/polyself.c`). Prayer fixes it as major trouble.
- Corpses: one older than about 50 turns can be tainted, and tainted meat is
  deadly food poisoning ("Ulch - that meat was tainted! You feel deathly
  sick.") unless cured (source, `src/eat.c`, `rotted`; two batch 4 deaths).
  Eat fresh kills, or lichens and lizards, which never rot.

## Shops (source, `src/shk.c`; played batch 4)

- Food on a shop floor is the shopkeeper's. Eating it bills you ("You owe
  ... for it!"); leaving without paying (`p`) angers the shopkeeper, who is
  far stronger than an early character. One batch 4 death.
- Digging a hole through a shop floor makes the shopkeeper grab your
  backpack as you fall ("grabs your backpack!", `src/shk.c` `shopdig`): you
  keep nothing. Walk out first.
- Breaking a shop or Minetown door (kicking it open) makes its keeper demand
  payment, and an unpaid demand angers them (`src/dokick.c`, `pay_for_damage`;
  batch 5: four deaths). Use the door's own open command.
- `obs.shop` says when you are in a shop and what you owe, from the entry
  message and `Iu`; read it before you leave (see `CLAUDE.md`).
