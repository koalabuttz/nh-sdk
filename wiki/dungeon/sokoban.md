# Sokoban

Read from `dat/dungeon.lua`, `dat/soko*.lua`, `src/hack.c` (`moverock`,
`test_move`, `could_move_onto_boulder`) and `src/trap.c` (`sokoban_guilt`,
`trapeffect_hole`), NetHack 5.0.

## Where and what

- The level just below the Oracle has a second up staircase; it leads up
  into Sokoban. Sokoban has 4 levels, entered at the bottom and climbed
  upward. Each level is one of two fixed layouts, and it is shown fully
  mapped when you arrive (`premapped`).
- Each level is a boulder puzzle: push the boulders (drawn `` ` ``, the
  rock class symbol, unless the boulder symbol option changes it;
  `src/symbols.c`) into the holes and pits that block the way to the up stairs.
  A boulder pushed into a hole or pit fills it ("The boulder fills a
  pit." or "plugs a hole").
- The top level holds the prize, a bag of holding (3 times in 4) or an
  amulet of reflection, guarded by a zoo full of sleeping monsters. The
  prize square is engraved Elbereth and has a cursed scroll of scare
  monster (`soko1-*.lua`). Picking up the prize is the "Sokoban prize"
  achievement; the benchmark's ladder counts it.
- Level difficulty for random monsters is higher than the depth number
  shown: Sokoban builds upward, and each level above the entrance counts
  2 deeper ([../mechanics/monster-generation.md](../mechanics/monster-generation.md)).

## Rules the game enforces

- Boulders cannot be pushed diagonally: "The boulder won't roll
  diagonally on this floor." (`moverock`).
- You cannot move diagonally between two boulders, or between a boulder
  and a wall (`test_move`).
- You cannot teleport on these levels (`noteleport`), nor dig through
  walls or floor on the levels marked `hardfloor`.
- Holes and pits cannot be avoided: levitating or flying over them still
  drops you in (`src/trap.c`: "You can't escape the Sokoban level
  traps"). Falling through a hole takes you down a level.
- Travel (`_`) never routes through boulders in Sokoban.

## Rules that cost Luck (`sokoban_guilt`, -1 Luck each)

- Squeezing past or onto a boulder's square (possible only carrying very
  little, or as a giant).
- Reading a scroll of earth (makes new boulders).
- Breaking a boulder (force bolt, striking), or turning one to flesh.
- Dismounting onto a boulder.

-1 Luck is serious: negative Luck makes prayer fail
([../mechanics/luck.md](../mechanics/luck.md)).

## Practical notes

- Plan each push before moving: a boulder pushed against a wall or into
  a corner may never move again, and a level can become unsolvable. If
  that happens, the only ways on are the ones that cost Luck.
- A boulder will not move if another boulder or a monster is behind it
  ("You try to move the boulder, but in vain." or "Perhaps that's why you
  cannot move past it."). Wait for the monster to move.
- `obs.find("`")` lists the boulders you can see (with the default
  symbol). Check `game.screen()` if unsure.
