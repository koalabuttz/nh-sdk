# Luck

Read from `src/attrib.c` (`change_luck`), `src/timeout.c` (`nh_timeout`),
`src/rnd.c` (`rnl`) and the callers named below (NetHack 5.0). Luck is
hidden: the status line never shows it.

## What Luck is

- A number from -10 to 10, plus up to 3 more either way from carrying a
  luckstone (`Luck` is `u.uluck + u.moreluck`). It starts at 0.
- Many rolls are "Luck-adjusted" through `rnl`: good Luck makes the good
  outcome more likely. Prayer fails outright with negative Luck (see
  [prayer.md](prayer.md)), and negative Luck makes many things go wrong
  at once, so avoid losing it.

## How it returns to normal

Every 600 turns (300 if your god is angry or you carry the Amulet), Luck
moves 1 step back toward its base value, unless a luckstone stops it
(`nh_timeout`). The base is 0, +1 at full moon, -1 on Friday the 13th, -4
once you have killed your quest leader, and +1 for an Archeologist
wearing a fedora.

NH-SDK seeded games play on a fixed day (`src/calendar.c` `getlt`: noon,
12 January 2000). That day's moon phase is 2 of 0..7, neither full nor
new, and it is not Friday the 13th, so seeded games start with Luck 0 and
base 0. It is not night, so night-only effects do not happen.

So a 3-point drop from praying too soon takes 1,800 turns to wear off
without help.

## Things that lower Luck

| Cause | Change | Where |
|---|---|---|
| Praying too soon | -3 | `src/pray.c` `prayer_done` |
| Killing a peaceful monster (lawful or neutral hero, most monsters): "You murderer!" | -2, and you lose intrinsic telepathy | `src/mon.c` `xkilled` |
| Killing a peaceful or tame monster, any hero | -1 (half the time for peacefuls, always for pets), on top of the above | `src/mon.c` |
| Killing a unicorn of your own alignment | -5 | `src/mon.c` |
| Killing a quest guardian | -4; your quest leader -20 | `src/mon.c` |
| Eating your own race (cannibalism) | -2 to -5 | `src/eat.c` `maybe_cannibal` |
| Breaking a mirror | -2 | `src/dokick.c`, `src/uhitm.c`, `src/dothrow.c` |
| Breaking eggs you laid | -1 each, up to -5 | |
| Hitting a blind, helpless monster | -1 one time in 500 | `src/uhitm.c` |
| An elf wielding iron | -1 | `src/wield.c` |
| Cheating in Sokoban (pushing a boulder diagonally is impossible; breaking boulders, reading earth, levelporting or squeezing past are the cheats) | -1 each time | `src/trap.c` `sokoban_guilt` |
| Sitting on a throne, some outcomes | -1 or -2 | `src/sit.c` |

## Things that raise Luck

| Cause | Change |
|---|---|
| Throwing a valuable gem to a co-aligned unicorn | +5 if you know what the gem is, +2 if you have named it, +1 if unknown; a worthless glass or a cross-aligned unicorn gives -1 to +1 or -3 to +3 (`src/dothrow.c`) |
| Sacrificing at an altar when your god is not angry and Luck is low | +1 or more (`src/pray.c`) |
| A luckstone or the Archeologist's fedora | see above |

Unicorns: throwing a gem at a unicorn is done with `t` and the gem, in
the unicorn's direction. A co-aligned unicorn is one whose alignment sign
matches yours (white is lawful, gray neutral, black chaotic).
