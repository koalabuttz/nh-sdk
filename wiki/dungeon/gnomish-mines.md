# The Gnomish Mines

Read from `dat/dungeon.lua`, `dat/minefill.lua`, `dat/minetn-*.lua`,
`dat/minend-*.lua` and `src/makemon.c` (`peace_minded`), NetHack 5.0.

## Where it is

- The branch stairs are on one level from Dlvl 2 to 4. That level has two
  down staircases; nothing on the map says which is which. `^O`
  (`#overview`) names "The Gnomish Mines" once you have seen the branch
  stairs or entered them. The branch is 8 or 9 levels deep.
- Minetown is the 3rd or 4th Mines level (so Dlvl 5 to 8). Mines' End is
  the last (Dlvl 10 to 13).

## Ordinary Mines levels (`minefill.lua`)

- One irregular cave with no rooms or doors, an up and a down staircase,
  2 to 5 gems or rocks, a tool, a few random objects, sometimes boulders,
  six traps.
- Monsters placed on each: 6 to 8 gnomes, a gnome leader (gnome lord or
  lady), 2 dwarves, 2 more `G`, and one more `h` or `G`, plus random
  arrivals.

## Who is hostile

Decided by race first ([../mechanics/monster-generation.md](../mechanics/monster-generation.md)):

- Human or elf hero: gnomes are hostile to humans by race (always); hill
  orcs are hostile to humans and elves. Dwarves are lawful: for a lawful
  hero usually peaceful, for others hostile.
- Dwarf or gnome hero: gnomes and dwarves are peaceful (race), so the Mines
  are mostly friendly.

Dwarves are the danger: level 2, speed 6, base AC 10 but usually
wearing armour. Their weapon attack does d8 plus the weapon's own damage
(`src/uhitm.c` `mhitm_ad_phys` adds `dmgval`): a dwarvish mattock adds
d12, so up to 20 a hit against an early character with 14 to 16 HP. Kill them from range or
avoid them; their pick-axes dig.

Batch 3 and 4 bots died in the Mines 15 times (`learnings/survival.md`).

## Minetown (`minetn-1` to `minetn-7`)

One of seven layouts, chosen at random. Six are towns with a temple (a
priest and an altar of random alignment), shops (general, tool, food or
delicatessen, candle, sometimes wand or book) and watchmen. The
watchmen are peaceful and get angry if you dip into or quaff from the
fountains in ways that dry them up, break shop doors, or anger a
shopkeeper. Gnomes and dwarves in town are generated peaceful.

The seventh, Orcish Town (`minetn-1`), has been overrun by orcs: no
priest (the altar is unaligned), empty shops, many hostile orcs. It is
dangerous for a low-level character.

The temple priest takes donations (`#chat` next to the priest; 5.0 rules
in `src/priest.c` `priest_talk`). The game prints two suggested amounts,
"How much will you offer (suggested: N or 2N)?". The base is your peak
experience level times a random 150 to 250 (higher after each time you
offered too little), multiplied up when you carry a lot of gold. Offering
at least N but less than 2N grants clairvoyance for a while; offering 2N
or more (but under 3N) grants divine protection, which lowers your AC by
2 to 4 the first time and by 1 each later time. Offering nothing makes
the priest say "Thou shalt regret thine action!".

## Mines' End (`minend-1` to `minend-3`)

The bottom level holds a luckstone (the "Mines' End" achievement counts
finding it), hidden among gems and rocks; one variant also has a mimic
pretending to be the luckstone.
