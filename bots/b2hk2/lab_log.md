# hk2 lab log

Notes from each session: what you tried, what happened, what to try next.
Record what burned time, so the SDK and the knowledge base can improve.

## Life 1: Agent, Valkyrie (lawful human), died on Dlvl 3, XL3, turn ~1972

Timeline and costs (approximate script runs):

- Character creation: `create.py` (1 run). The YnNeed "pick for you?" answered `n`,
  then menus. Valkyrie chosen by selecting the row that starts with "Valkyrie".
  Worked first try. Tutorial menu: chose "No, just start play" (not seen directly,
  the menu handler selected it).
- Travel to a frontier square did nothing on the first try (`t1.py`, 1 run). The
  second try (`t2.py`) with an explicit PositionNeed answer did move (turn 1 -> 10).
  Not reproduced; I did not find the cause. (INTERFACE, minor, 2 runs)
- `game.obs.cursor` is NOT the hero position after a travel prompt: it sits on the
  travel cursor. The first `play.py` attacked a direction because of this
  (`attack b` on nothing). Fix: use `find("@")`. (INTERFACE/SELF, 1 run)
- Exploration. Frontier BFS took several iterations to get right (about 6 runs):
  1. Monsters on the only doorway made the frontier empty ("nothing left to explore"). (SELF)
  2. Dark corridor walls stay blank forever, so "unknown next to me" is never resolved.
     Fix: count a square as unexplored only if I have never stood on it. (SELF/GAME)
  3. Open doors are brown '-' or '|', walls are gray. The glyph alone is ambiguous.
     Needed `cell.color == "brown"`. Would be nice if the SDK exposed door/wall kind. (INTERFACE, 2 runs)
  4. Objects ('%', ')', '[', '$') blocked my BFS. Needed "any non-blank non-wall is walkable". (SELF)
- Downstairs under an object. The '>' glyph is hidden by a corpse or item lying on it.
  `find(">")` returned None after a kill dropped a '%' on the stairs. I had seen the
  stairs at (39,12) earlier in the same run, so I persisted the position in
  `memo.json`. Cost ~6 runs. (INTERFACE; NetHack shows the top object, not the feature.)
- `#terrain` extended command: works (`#`, LineNeed extcmd, `type("terrain")`, then
  a MenuNeed with "known map without monsters, objects, and traps"). Then the game
  printed "You are too disoriented for this." and the map did not show. Not resolved;
  I gave up on it and used the memo file. (INTERFACE/GAME, 2 runs)
- Hunger. I ignored hunger at first. The character reached "Hungry" around turn 750,
  then "Fainting" around turn 900. I ate one food ration (`eat.py`). The status line
  was `hunger:Fainting`, which the screen() summary shows. Valkyrie starts with only
  2 food rations. The bot ate them both by turn ~1000. (GAME: I should have tracked food
  from the start and eaten when Hungry, and planned corpse food. Cost: 1 fainting spell.)
- Running out of food: my `eat_if_hungry` pressed `e` then `d` in a loop with no food.
  `e` with no food gives only "You don't have anything to eat." and no prompt, so the
  YnNeed branch never ran and the loop repeated 200 times with no turns passing. Burned
  one whole 200-step run. (SELF; then fixed with NO_FOOD detection.)
- Death: killed by a kitten (a hostile one, not my pet) on Dlvl 3 at turn ~1972.
  Chain of causes:
  1. `adjacent_monsters` excluded `f` (to avoid attacking my pet). The hostile kitten was
     never attacked. (SELF)
  2. Hungry, no food, HP fell to 4/27. The pray path called `handle_prompts` BEFORE
     answering the "Are you sure you want to pray? [yn]" confirmation, and the generic
     handler answers `n` to yes/no prompts. So the prayer was cancelled and I stood there.
     The transcript shows "pray" typed and then "The kitten bites!" x6. (SELF, fatal)
  3. Starvation meant no reserve HP. (GAME)
  Lesson for the next life: answer the pray confirmation with `y` first, and never
  exclude a monster letter from attacks.

## Life 2: starting now

Life 2 (Valkyrie, female human lawful, the role forces female) notes:

- create.py (1 run) worked; it chooses Valkyrie, human, lawful, "Yes; start game", then
  "No, just start play". The menu rows are "a - a Valkyrie" style, the text returned by
  `menu_rows()` has the key stripped, so matching on `r.text` works.
- The dungeon is NOT the same as life 1. My memo of Dlvl 1 stairs at (39,12) pointed at
  unexplored stone, and travel stalled for ~40 steps. Cost: 2 runs. Fix: memo entries
  are dropped when the remembered square is still blank. (SELF/INTERFACE: nothing in the
  SDK tells you the game changed; the new character simply has a new level.)
- Dlvl 1 locked door: "This door is locked." Walking into it does nothing. Fix:
  `^D` then a direction key (KeyNeed direction) kicked it open in 2-3 kicks. (GAME/knowledge.)
- Lichen/mold `F`: I excluded F from melee and from walkable squares. Molds have passive
  damage, so this is a deliberate choice, not verified in play.
- Eating: food rations were used up by about turn 1500 (2 rations). With no food, `e`
  prints "You don't have anything to eat." and NO prompt. Prayer at "Weak" with
  HP 20/20 fixed hunger ("Your stomach feels content").
- Lycanthropy: a werejackal 'd' bit me on dlvl 4. The hero changed into a jackal form
  (status title "Agent the Werejackal", `HD:2`, HP max 10). In that form the hero glyph
  is 'd', not '@'. Note: `find("@")` then fails and `pos()` falls back to the cursor.
  I did not check whether the cursor is on the hero in that form. (INTERFACE/unknown.)
- Death 2: killed by a grid bug and a newt on dlvl 4 at turn ~2300, XL3, after the
  jackal form ended ("You return to human form!") and HP dropped from 18 to 0. The
  transcript shows ~30 turns of "The grid bug bites! / The newt bites!" while my loop kept
  running travel steps and did not attack them. I did not find the cause. Suspects:
  pos() in the animal form, and travel stepping past attackers. (SELF, probably.)
  The script had no retreat and no check that a monster was actually attacked.

## Life 3 (started after life 2's death)
- create.py: 1 run, same as life 2.
- play.py: dlvl 1 stairs found without a memo this time (memo was reset). Descended at
  turn 87 at XL1 (the XL-gate allows dlvl 1 at XL1, by design).
- The XL gate (`xl < dlvl and bfs_frontier() is not None` skips the stairs) did not hold:
  I reached dlvl 3, 4, 5, 6 at XL1. Either bfs_frontier() returned None (so the level was
  "explored" as far as the BFS could tell) or the gate logic is wrong. Not investigated.
  (SELF: the dive at XL1 is my logic bug. Result: HP 11/16 on dlvl 6 at turn 835.)
- Resting when HP < 50% with nothing adjacent (5 searches per iteration) was added and
  seemed to work, but it was not stress-tested.
- Stopped at about 70 script runs in total (over all lives) and saved the game with
  `nhsdk stop hk2` while alive on Dlvl 6.

Status at stop: Agent the Valkyrie, XL1, HP 11/16, Dlvl 6, turn 835, food: 1 ration
eaten at about turn 800 (one left in the pack, unverified), not hungry.
