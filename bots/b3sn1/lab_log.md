# b3sn1 lab log

## Life 1: seed 101 (Valkyrie, human, lawful, female)
- R1-R4: character creation via menus took 4 runs (select by text worked; "female" row absent since role forces it - not an error but select() raised ChoiceError, harmless). SELF/INTERFACE minor.
- R5-R12: wrote own explore lib (bots/b3sn1/lib.py). Time sinks:
  - SELF: strict mypy rejections on first drafts (hero None etc.), ~3 attempts, no game time lost.
  - INTERFACE: when standing in a fog cloud's vapor region, game.obs.hero is None (hero glyph replaced by region). Workaround: game.obs.cursor holds hero position. ~2 runs.
  - GAME: "Step into that vapor cloud?" yn prompt blocks travel. ~1 run.
  - SELF: my frontier logic treated every corridor square as frontier -> ping-pong; closed doors need `o`; open doors drawn '-'/'|' brown not walkable in my BFS. ~4 runs.
  - GAME/INTERFACE: `_` travel does not path around boulders; with a monster behind boulder it oscillated step by step ("stopped"). ~3 runs. Own BFS walk_to fixed it.
  - SELF: picked up a chest with ',' (600 wt) then kicked it open (broke a potion; chest was otherwise empty). ~4 runs, wasteful. Don't kick chests; #force or ignore.
  - INTERFACE: screen() columns are offset by label width; obs coordinates != printed columns, so I mis-targeted '>' by one. Use obs.find / rows().
- R~35-48: dive.py (explore + descend loop) worked: Dlvl 2..6 by T1236. Hunger "Hungry" at T755 (GAME), ate the only food ration. Valkyrie here starts with +1 spear, not long sword. Dead-end corridors and closed rooms need searching (GAME), kicked locked doors open ('^D' + dir works). SELF: marking frontier as visited before arriving lost frontiers (cost 2 runs). SELF: picked up red mold corpse accidentally with ','.
- R~49-66: Dlvl 7 at T1419. Fainting at T1702 (GAME: only one food ration, nutrition ~1/turn; "Hungry" at 755 and ~1615; I did not watch it, SELF) - prayed at T1702 (HP 5 + Fainting), "well-pleased", fixed both. Dlvl 7 had a hidden-corridor level: took ~8 runs (GAME/SELF): needed dead-end searches (added deadends() to lib) and hidden doors in wall; hunger #2 at T2443. Dlvl 8 at T2471, Dlvl 9 at T2512 (XL5, HP46).
- INTERFACE: `nhsdk run` type-check on every run is strict; lots of None-handling for obs.hero, game.last (Optional). Cost ~4 failed runs total.
- SDK feature notes: travel() great for known paths but stops each step when a monster is in view and cannot path around boulders; settle OK; select by text OK; game.last.quiet useful for detecting blocked moves; look() useful to ID monsters.

## Life 1 result (seed 101)
- DIED: killed by a raven, Dlvl 9 (deepest 9), T2705, XL5. Hunger not the cause (prayed at T1705 and T2542; both worked), but hunger forced both prayers, so prayer was unavailable when HP fell to 2.
- SELF: my explore loop opened a locked door and walked on with no HP guard inside fights; went 44 -> 2 HP in ~6 turns against ravens (blinding, "It bites!", messages only "You kill it!"). Then I rested with `count s 100` while a raven was still adjacent and blind - fatal. Should have gone upstairs/used Elbereth (engrave) or fled; should have checked monsters before resting.
- INTERFACE: when blind, attackers appear as "It" and nothing on the map; `game.last` messages through log.last() missed earlier turns inside a long count/loop.
- No second life started: run budget (~74) used up. Seed 102 not used.
