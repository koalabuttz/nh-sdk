# Which monsters appear, and which are peaceful

Read from `src/makemon.c` (`rndmonst_adj`, `uncommon`, `align_shift`,
`peace_minded`), `include/monst.h`, `src/dungeon.c` (`level_difficulty`),
`src/allmain.c` (`maybe_generate_rnd_mon`) and `src/mklev.c`, NetHack 5.0.
Each monster's difficulty and frequency is in its entry under
[../monsters/](../monsters/index.md).

## How often new monsters arrive

- When a level is made, each room gets a monster with chance 1 in 3
  (always, once you carry the Amulet), and it is generated asleep in some
  cases (`src/mklev.c`, `src/makemon.c`).
- After that, each turn a random monster is created somewhere on the level
  with chance 1 in 70 (1 in 50 below the Castle, 1 in 25 once you have
  done the invocation) (`maybe_generate_rnd_mon`). So waiting or resting
  in one place for 700 turns brings about 10 new monsters.

## How strong they are

A random monster is chosen among those whose difficulty (the "difficulty"
number in the monster pages) lies in

```
minimum = level difficulty / 6
maximum = (level difficulty + your experience level) / 2
```

(`monmin_difficulty`, `monmax_difficulty`). Level difficulty is the
dungeon depth (`Dlvl`), with corrections: in Sokoban, which builds upward,
it is higher than the shown depth; with the Amulet it is the deepest level
you reached.

So both going deeper and gaining experience levels make harder monsters
appear. Examples: on Dlvl 1 at XL 1 the maximum is 1 (jackal, fox,
kobold, goblin, sewer rat, grid bug, lichen, kobold zombie, newt); on Dlvl 4 at XL 4 it is 4; on Dlvl
10 at XL 8 it is 9.

Within that range a monster is picked with weight equal to its frequency
(0 to 7, in the monster pages), adjusted for the dungeon branch's
alignment and the temperature of the level. Monsters marked "only
generated specially" or "unique" never appear at random; "only in
Gehennom" ones appear only there, and Gehennom excludes lawful monsters
(`uncommon`). Genocided and extinct species are skipped. Some monsters
come in small or large groups ("small groups", "large groups" in the
monster pages): a jackal is rarely alone.

Special levels (the Mines, Sokoban, the Oracle, Big Room...) also place
their own monsters from `dat/*.lua`.

## Peaceful or hostile (`peace_minded`)

Decided when the monster is made, in this order:

1. "always peaceful" in the monster's traits: peaceful. "always hostile":
   hostile.
2. Your quest leader and guardians are peaceful; the nemesis is hostile.
3. Race: monsters of a race that likes yours are peaceful, of a race that
   hates yours hostile. See the races table in
   [../roles/data.md](../roles/data.md). The important case: for a human
   hero every gnome and orc is always hostile; for a dwarf or gnome hero
   gnomes and dwarves are peaceful.
4. A monster whose alignment sign differs from yours (lawful, neutral,
   chaotic) is hostile.
5. Same sign: peaceful with probability
   `(1 - 1/(16 + your alignment record)) x (1 - 1/(2 + |monster alignment|))`,
   so a strongly co-aligned monster is usually peaceful. A neutral
   (alignment 0) monster with a neutral hero is peaceful about half the
   time.

Example for a lawful human Valkyrie (record 0): dwarves (lawful 4) are
peaceful about 78% of the time (`15/16 x 5/6`); gnomes and gnome leaders
and hill orcs are always hostile.

Peaceful monsters are shown no differently on the map. Farlook (`;`)
says "peaceful". Moving into one asks "Really attack the gnome?"; see
`learnings/combat.md`. Killing one costs Luck and alignment
([luck.md](luck.md)).
