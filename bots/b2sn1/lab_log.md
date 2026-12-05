# sn1 lab log

## Life 1 (Valkyrie) - died T647 Dlvl1
- SELF: create.py first version matched "Yes" and chose "Yes, do a tutorial" -> episode closed, wasted 3 runs.
- INTERFACE: after death/episode close `nhsdk start` said "already has a running session" once; had to `nhsdk stop --abandon`, then start worked.
- INTERFACE: `_` travel first shows a tip as a MenuNeed (not a PositionNeed); needs game.select([]) before `>` `.`.
- SELF/GAME: explorer used F-direction on any letter adjacent, probably attacked my own pet (luck penalty) -> prayer at HP1 failed ("You begin praying" then died with possessions-identify prompt). Walked into zombie+jackals+newts at a doorway with 16 HP.
## Life 2 - starved T2400 Dlvl2
- SELF: no hunger handling; ate the only ration at Hungry; explorer spent ~1700 turns on Dlvl2 not finding '>' (no stairs seen; dead-end search mode too slow). Fainted and died.
- INTERFACE: open doors are '|'/'-' with brown color; had to read cell colors to know passable.
- INTERFACE: script exit code/kill: a death only visible as hitpoints:0 in last status line; nhsdk state then says no session.

## Life 3 (Valkyrie) - starved/died ~T3300 Dlvl4 (probably Gnomish Mines)
- INTERFACE: game.count("s", 20) raises InvalidAction kind at a command prompt (count is yn-only). Had to use game.keys("20s"). Cost 1 crashed run.
- INTERFACE: `_` then `>` then `.` travel works but needs the tip menu dismissed (select([])) first; ~4 keys per travel.
- SELF: Explorer wasted ~2000 turns on Mines level 4 (cave maps; 4-dir BFS frontier is poor) and ran out of food. Prayer when Weak did not fix hunger (had probably already prayed for low HP ~1300 turns earlier, or pray prompt flow wrong; never saw the text).
- GAME: took the first '>' on Dlvl2 which led to Gnomish Mines (no food, huge maps). Should prefer main-branch.
- SELF: mixing PRAY_DONE logic; script crashes lost no game state though (game waits at same prompt).

## Life 4 - died ~T3400 Dlvl4, Weak from hunger
- INTERFACE: ':' (newt) was in my passable set and I'd not treat it as a monster; "no plan" stall. Fixed by treating ':' as monster.
- SELF: even with a food ration eaten at Hungry, ~1500 turns/level exploring => starvation. Explorer too slow (single-step, dead-end search 12s x3).
- UNKNOWN: #pray at Weak (T3340) printed HP/hunger unchanged; I did not read the prayer messages (my pray() swallowed AckNeed text). Prayer flow `#` + type("pray") + "y" does reach "You begin praying to Odin." (seen in life 1).

## Life 5 - alive at end, Dlvl4, XL5, 56HP, T3527 (saved with nhsdk stop)
- #pray at Weak worked at T~2000 (hunger cleared) when no earlier prayer. In life 4 the failure was probably prayer timeout from earlier low-HP prayer.
- SELF: explorer stalls behind boulders in corridors on Dlvl4: ~900 steps burn only ~44 game turns per run (moves into boulders that don't move cost no turn but cost script steps). 3 runs wasted.
- GAME: Dlvl 1-4 each took 600-2000 turns because exploration is one key per call without travel; hunger is the main clock.
