# The dungeon's layout

Read from `dat/dungeon.lua` and `src/dungeon.c` (`level_range`,
`init_dungeons`), NetHack 5.0. "base, range" in the file means "level
`base` to `base + range - 1`"; a negative base counts from the bottom.
In NH-SDK seeded games the layout is fixed by the seed; the overview
(`^O` or `#overview`) lists what you have found.

## The main dungeon (The Dungeons of Doom)

25 to 29 levels deep. Special levels and branch entrances in it:

| What | Where | Notes |
|---|---|---|
| Gnomish Mines entrance | Dlvl 2 to 4 | a second down staircase; see [gnomish-mines.md](gnomish-mines.md) |
| Oracle | Dlvl 5 to 9 | the Oracle in a centre room with fountains and centaur statues; see [oracle.md](oracle.md) |
| Sokoban entrance | one level below the Oracle | a second up staircase on that level leads up into Sokoban; see [sokoban.md](sokoban.md) |
| Big Room | Dlvl 10 to 12, only in 40% of games | one huge lit room full of monsters |
| Quest portal | 6 or 7 levels below the Oracle (Dlvl 11 to 16) | a magic portal; your quest needs XL 14 |
| Rogue level (a tribute level) | Dlvl 15 to 18 | |
| Fort Ludios portal | Dlvl 18 to 21 | inside a vault, only if a vault exists there |
| Medusa's island | 4 to 1 levels above the Castle | needs a way to cross water and protection from her gaze |
| Castle | the bottom level | the wand of wishing; a trap door leads to Gehennom |

Gehennom (20 to 24 more levels, mazes, no prayer help) lies below the
Castle, then the Elemental Planes and the Astral Plane.

## Branches

| Branch | Levels | Entered from |
|---|---|---|
| The Gnomish Mines | 8 or 9 | stairs down, Dlvl 2 to 4 |
| Sokoban | 4, going up | stairs up, the level below the Oracle |
| The Quest | 5 or 6 | magic portal |
| Fort Ludios | 1 | magic portal |
| Gehennom | 20 to 24 | the Castle's trap doors (Valley of the Dead first) |
| Vlad's Tower | 3, going up | stairs up from Gehennom level 9 to 13 |

## Depth and danger

Monster difficulty grows with depth and with your experience level
([../mechanics/monster-generation.md](../mechanics/monster-generation.md)).
Going down fast without gaining levels meets monsters made for the depth
but only half-scaled to you: the maximum difficulty is `(depth + XL) / 2`.
