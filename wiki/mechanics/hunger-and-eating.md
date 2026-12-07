# Hunger and eating

Read from `src/eat.c` (NetHack 5.0). Item nutrition is in
[../items/food-data.md](../items/food-data.md); a corpse's nutrition, and
what eating it can give, is in its monster's entry under
[../monsters/](../monsters/index.md).

## The hunger counter

- A new character starts with 900 nutrition (`init_uhunger`).
- Each turn costs 1 nutrition (`gethungry`, called once a turn from
  `src/allmain.c`), unless you have slow digestion. Asleep or fainted, the
  turn costs 1 only one time in ten.
- Each melee attack you make also calls `gethungry` (`overexertion`,
  `src/hack.c`), so fighting burns food faster than walking.
- Extra costs, each about 1 nutrition every other turn on average (the
  game rolls `rn2(20)` each turn and charges on some results): regeneration
  that is not from an artifact; being Stressed or worse; the Hunger
  property; Conflict; each worn ring (except meat rings and +0 rings that do
  nothing); a worn amulet; carrying the real Amulet. Rings and the amulet
  are charged only on one roll in twenty each, so a ring costs about 1
  nutrition per 20 turns.
- Casting a spell costs nutrition too (`src/spell.c`).

## Hunger states (`newuhs`)

| Nutrition | Status shown | Effect |
|---|---|---|
| more than 1000 | `Satiated` | eating more can choke you (below) |
| 151 to 1000 | nothing | |
| 51 to 150 | `Hungry` | none |
| 1 to 50 | `Weak` | Strength drops by 1 while it lasts |
| 0 or less | `Fainting` | you faint for several turns at a time, helpless |

You die of starvation when nutrition falls below `-(100 + 10 * Con)`. So a
character that never eats is Hungry around turn 750, Weak around turn 850,
and starts fainting around turn 900.

Weak and Fainting are major trouble for prayer; Hungry is only minor
trouble. See [prayer.md](prayer.md).

## Choking

- If you start eating while `Satiated` and your nutrition reaches 2000,
  you choke (`lesshungry`, `choke`). Unless you are breathless or have the
  Hunger property, there is only a 1 in 20 chance you vomit instead of
  dying ("You choke over your food ration. You die...").
- At 1500 the game warns "You're having a hard time getting all of it
  down." and, with the default `paranoid_confirmation`, asks "Continue
  eating?". Answer `n`.
- Never start a meal while Satiated.

## How long eating takes

- Each food has a base delay in turns (the "Turns to eat" column in
  [../items/food-data.md](../items/food-data.md)): food ration 5, cram ration 3,
  lembas wafer 2, most fruit 1.
- A corpse takes `3 + (corpse weight >> 6)` turns (`eatcorpse`).
- Being attacked interrupts a meal ("You stop eating."). The item stays
  partly eaten and eating it again resumes it.

## Old food that is not a corpse

- Any food item except lembas wafers, cram rations and fortune cookies,
  older than 30 turns (50 if blessed), has a 1 in 7 chance each time you
  start eating it of being "rotten" ("Blecch! Rotten food!"). A cursed one
  is always treated that way. The effects (`rottenfood`): 1 in 4
  confusion for 2d4 turns; otherwise 1 in 4 blindness for 2d10 turns;
  otherwise 1 in 3 you pass out for 1 to 10 turns. Its remaining nutrition
  is halved. Food made at the start of the game counts its age from turn
  1, so a starting food ration can do this too. It is not deadly by
  itself, but passing out next to a monster can be.
- A rotten egg ("Ugh. Rotten egg.") makes you vomit later.

## Corpses

How old a corpse is decides whether it is safe (`eatcorpse`). The game
computes `rotted = age / (10 + rn2(20))`, where `age` is turns since the
monster died, then adds 2 if the corpse is cursed or subtracts 2 if
blessed.

| rotted | What happens |
|---|---|
| more than 5 | "Ulch - that meat was tainted! You feel deathly sick." Food poisoning: you die in 10 to 19 turns unless cured |
| more than 3 (always above 5, 4 in 5 at 4 or 5) | "You feel sick." Lose 1d8 HP, nothing worse |

For an uncursed corpse that means:

- younger than 40 turns: never tainted, never sick;
- 40 to 59 turns: never tainted, may cost 1d8 HP;
- 60 turns or older: may be tainted; at 174 turns or older always tainted.

Corpses that never rot: lizard, lichen, acid blob, and the Riders
(`nonrotting_corpse`). Lizards and lichens are the safe food to carry.

Cures for food poisoning (deadly "Sick"): prayer (it is major trouble),
applying a unicorn horn that is not cursed, an uncursed or blessed potion of
extra healing or full healing, a blessed potion of healing, eating a
eucalyptus leaf that is not cursed. Sickness resistance makes tainted meat
harmless ("It doesn't seem at all sickening, though...").

### Corpses that hurt or kill whatever their age

These come before the age check in the code and can kill a full-HP early
character:

- Cockatrice or chickatrice: you turn to stone and die at once, unless you
  resist stoning (`cprefx`). Medusa likewise.
- Green slime: you start turning into slime (10 turns to die unless
  cured).
- Death, Pestilence, Famine: instantly fatal.
- Acidic corpses ("acidic corpse" in the monster's traits): 1d15 damage
  unless you resist acid. They also cure stoning if you are turning to
  stone.
- Poisonous corpses ("poisonous corpse" in the traits): 4 in 5 chance of
  "Ecch - that must have been poisonous!": lose 1d4 Strength and take
  1d15 damage, unless you resist poison.
- Your own race: "You cannibal! You will regret this!" Luck drops by 2 to
  5 and monsters are aggravated for good (`maybe_cannibal`). Cave dwellers and
  orcs are exempt. A human hero must not eat corpses of anything flagged
  human (most `@`, including were-creatures in human form), and an elf must
  not eat elves.
- Dogs and cats (little dog to large dog, kitten to large cat): you
  aggravate monsters permanently.
- Were-creatures in human form (`@` werejackal, wererat, werewolf): you
  catch lycanthropy.

A corpse that is not tainted still has a 1 in 7 chance of being "rotten"
like other food (above).

### What corpses can give you (`cpostfx`, `corpse_intrinsic`)

- If a monster can give more than one intrinsic, the game picks one of them
  at random, then rolls for it. The monster pages list "Eating the corpse
  can give"; teleportitis, teleport control and telepathy come from the
  monster's traits (teleports, teleport control) and from floating eyes and
  mind flayers (telepathy).
- The roll succeeds when the monster's level is more than `rn2(chance)`:
  chance 15 for the resistances (so a level 3 monster gives it 3 times in
  15), 10 for teleportitis, 12 for teleport control, 1 for telepathy (a
  floating eye, level 2, always gives telepathy). Killer bees and scorpions
  give poison resistance with chance 1 one time in four.
- Giants can raise Strength.
- Eating a newt, or anything that casts spells, can restore some energy.
- Eating anything that stuns or hallucinates (and violet fungi) makes you
  hallucinate for 200 more turns.
- Wraith: gain a level. Nurse: full HP.

## Tins

Opening a tin takes many turns without a tin opener. What is inside
decides the nutrition (`tintxts`): from -50 (rotten) to 500 (pureed), and
spinach raises Strength. Tins never rot into tainted meat, so a tin of a
cockatrice is still deadly but a tin of an old corpse is not tainted.
