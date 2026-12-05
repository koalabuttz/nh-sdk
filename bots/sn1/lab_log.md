# sn1 lab log

Notes from each session: what you tried, what happened, what to try next.
Record what burned time, so the SDK and the knowledge base can improve.

## Session 1

- Goal:
- Observations:
- Next:

## Summary (3 characters, ~50 runs)
- Explorer (lib.py explore_step): BFS to nearest unvisited frontier + `_` travel with position, handles doors (open by moving, kick locked with ^D), '>' via travel+press.
- Deaths: #1 hunger/fainting (my loop searched thousands of turns), #2 crossbow gnome in Mines at 13/45 HP.
- Lessons: monitor Hungry (eat at Hungry, 1 food ration at start, hungry at T~750); a '>' on Dlvl2-4 can be the Mines branch (gnome/dwarf hordes, no doors); retreat upstairs at HP<50% not 30%; F (lichen=bright green only) must not be meleed otherwise; travel `_` + game.position works well; #overview parse for Mines detection never worked (never confirmed format).
- Gotchas: wall glyphs '-'/'|' in brown are open doors; items on corridor squares hide corridor; character-creation menus differ by race.
