# hk3 friction log

Runs counter at each entry (nhsdk run invocations so far, excluding new/start/stop).

## F1. Character creation: first script had to guess the menu flow (runs: 1-2)
- Trying to: pick Samurai after answering `n` to "Shall I pick ... for you?".
- What happened: the role menu is `MenuNeed` mode `one`. The starter template has no menu handling, so my first script just printed and broke. Second script worked with menu text matching. Note: the race menu was skipped (human forced), and the gender menu showed `m - male | f - female`; my fallback `first_selectable` would have picked male too.
- Cost: 2 runs.
- Cause: learnings/character-creation.md covers the flow but not the exact menu text; the SDK is fine. Mild friction only.
- Workaround: `pick_menu(game, "Samurai")` with a regex on `menu_rows()` text, and handling "Do you want a tutorial" by matching "No, just start play". Works.

## F2. Pet swap loop: "attack" the pet forever (runs: 3)
- Trying to: fight adjacent monsters and otherwise explore.
- What happened: the starting little dog `d` was adjacent. Moving into it swaps places (no attack, no message problem), so my loop kept "attacking" the same cell. 300 steps spent, 224 game turns, no progress. Screen line: `attack d at (28, 4) hp (15, 15) -> (15, 15)` repeated ~100 times.
- Cost: 1 full run, wasted.
- Cause: the interface gives no tame/hostile flag on the map. Only farlook tells. This is an interface gap (the map char does not say pet vs wild).
- Workaround: farlook (`;` then position) and check for "tame" or "peaceful" in the message line. See F3.

## F3. Farlook (`;`) returned a menu once and a position prompt once (runs: 4-6)
- Trying to: identify an adjacent monster.
- What happened: run 4 raised a traceback after `;`; the need was a `MenuNeed` titled "Pick a monster, object or location." (mode none). I did not capture the full traceback before I changed the probe. Run 5 printed `menu text` and cancelled, which worked. Run 6 got `PositionNeed` for the same key press and `game.position(x, y)` gave the message `d a dog or other canine (tame little dog called Hachi)`.
- So `;` gives a menu in some states and a position prompt in others. I have not worked out which. Possibly the menu is a getpos "gather" menu that appears after an earlier prompt.
- Cost: 3 runs (one traceback, two probes).
- Cause: SDK/interface. The docs say `PositionNeed` for farlook, and the SDK does not say a menu can appear first. Not a game rule.
- Workaround: `look_at()` in lib.py handles both (cancels a menu, answers a position).

## F4. Locked door stalls the planner (runs: 7-8)
- Trying to: reach unexplored rooms.
- What happened: moving into a locked door prints "This door is locked." and does not move. My planner added the door to `avoid`, then reported "nothing left to explore" with stairs still unfound.
- Cause: game rule (locked doors need kicking; autoopen does not unlock). The SDK does not help; it is not an SDK bug.
- Workaround: `kick_door()` sends `^D` then the direction until the `+` changes. Kicks worked on the first try.

## F5. Stairs under the hero are invisible to the map scan (run 8)
- Trying to: descend once the stairs were seen.
- What happened: I had seen `>` earlier, then walked onto it. The map shows `@` on it, so my planner (which checks start == goal only for non-start squares) reported "nothing left to explore" while standing on the stairs.
- Cause: my own bug (the BFS skipped the start square). I fixed it in lib.plan by returning `[]` when the hero is on the known down stairs.
- Lesson for the SDK: the observation shows only the top glyph. A `Cell` for "what is under me" would help. Could ask the game's `:` (look here) command, but that costs a turn? It does not. Not tested.
- Cost: 1 run.

## Running total
- Runs used so far: 9. Character 1 is at Dlvl 2, turn 460, HP 15/15.

## F6. Status text is padded (runs: 12-13)
- Trying to: check `hunger` == "Weak" before praying.
- What happened: `game.obs.status_text("hunger")` returned `'Weak    '` (trailing spaces; the screen line is `hunger:Weak     hitpoints:...`). My equality test failed and no prayer happened (run 12: "hunger: Weak" printed, no "praying" line). Fixed with `.strip()`.
- Cause: SDK. The status text is padded to a column width and the SDK does not strip it. Interface problem, cheap to fix in the SDK.
- Cost: 1 run.

## F7. Samurai has no food and Weak hunger came at turn ~880 (runs: 12-13, 20)
- Inventory (run 12): a katana, b wakizashi, c yumi, d 43 ya, e splint mail. No food.
- Turn 881: `Weak`. Prayer at turn 881 fixed it ("Your stomach feels content"). Turn ~1935: `Weak` again.
- Cause: game rule. Samurai do not start with food in this build, and I did not eat any corpse yet. Not an SDK problem. My dive script does not seek corpses unless `%` is visible.
- Lesson: eat fresh corpses of kills (`e` with the corpse under you, answer `y` to "eat it?"). Not yet verified in play at the time of writing.

## F8. Hidden-door search walked in circles (runs: 15-17)
- Trying to: find the exit from a closed arrival room on Dlvl 4 (no visible door, 11x3 room).
- What happened (run 15): my plan had no goal, so it printed "nothing left to explore" and searched in place. Then run 16: 400 steps, 310 game turns, no search at all. Debug (run 17, a read-only planner dump) showed `wall spots 20` and `spot plan [(57, 11)]` while the hero stood at (57, 12). The fault: the hero's `@` glyph hides the floor char, so my wall-spot filter (which requires `.`) excluded the hero's own square. The planner always walked to another spot. Fixed by adding the hero's square by position.
- Cause: my code (the observation shows only the top glyph of a cell). The SDK does not mark "floor under the hero". A real interface cost: the map is ambiguous under the hero.
- Cost: about 3 runs and ~300 game turns.

## F9. Known trap blocked the route, and "Really step onto ...?" was declined (run 18)
- My planner treated `^` as blocked, so no path went through the falling rock trap in the only corridor. When the route was forced through it, settle answered `n` to the yes/no prompt, and the explore stalled.
- Fix: traps are walkable in plan; `step_to` answers `y` to "Really step onto" when HP is at least 60%.
- Cause: my choice. The game asks for confirmation before stepping on a known trap; the SDK does not prevent this.

## F10. Dead-end corridor not searched (run 19)
- After the room's hidden west door, the corridor ended in rock. Wall-based search spots did not include corridor dead ends. Added: corridor squares with at most one open neighbour become search spots. Cost: 1 run.

## Running total
- Runs used so far: 20. Character 1: Dlvl 4, XL2, turn ~1935, HP 26/26, Weak from hunger (prayed at turn 884; prayer also at about 1935).

## F11. Death: meleed a blue jelly (run 26)
- Trying to: clear the corridor to the Dlvl 6 down stairs.
- What happened: the planner stalled, and the fight loop kept attacking an adjacent `j` (not tame, not peaceful, so farlook said hostile). Messages: "You hit the blue jelly." "You are suddenly very cold!" "You die..." HP went from 51 to 0 in about 27 turns. End screen: "killed by a blue jelly", Dlvl 6, turn 3407, XL5.
- Cause: my script (no rule for passive-damage monsters). The game rule (a blue jelly's passive cold damage) I did not know well enough to avoid. The SDK did not warn about it. The farlook text ("j a jelly (blue jelly)" style) was enough to tell. Fixed for the next character: DO_NOT_MELEE in lib.py covers jelly, mold, floating eye, acid blob.
- Also: my HP prayer threshold (1/7 of max) cannot save you from a burst of passive damage. A retreat or earlier threshold would have been better. Not built yet.
- Cost: character 1. About 26 runs used in total at this point.

## F12. Shop: picked up goods, then a shopkeeper blocked the only gap (runs 39-46)
- Trying to: pick up food on the floor (my FOOD_WORDS rule) on Dlvl 2.
- What happened: the square said "You see here a tripe ration (for sale, 23 zorkmids)" and my script picked it up. Fixed: skip "for sale". Then drop_unpaid() drops "(unpaid" items from `i`. That part worked (three drops in run 40).
- Later the hero was boxed in the shop with the shopkeeper in the gap. Stepping into a peaceful monster asks "Really attack?" (answered n, no turn passes). My loop repeated no-turn actions for 80 iterations; the new no-progress guard stopped it.
- Cause: my planner (no shop logic) plus the game's shopkeeper rule. The game rule: you cannot pass a shopkeeper who stands in the door while you owe or carry unpaid goods.
- Cost: about 6 runs (39-46), and this was the most expensive stall after the search issues.

## F13. hero() read the cursor, which stays on the last farlook target (runs 43-46)
- Trying to: find my own square.
- What happened: `game.obs.cursor` was documented as "usually on the hero". After a farlook (`;` + position) the cursor sat on the monster looked at, which was the shopkeeper (6,5), not me (6,3). My exit_shop script printed `at (6, 5)` and stepped the wrong way.
- Fix: hero() takes the only '@' when there is one; with two, the one nearest the last known hero square; at the start of a run (no memory), the cursor only if it is on an '@'. This still fails at a run start with two '@' on the map and a stale cursor, which is what stopped character 2 at the end.
- Cause: the interface. The SDK doc says the cursor is usually on the hero. It is not after a position request. A `Game.hero()` or a "player position" field in the observation would fix this.

## F14. Searching: the spot list is nearest-first and wastes runs (runs 15-38)
- Several runs of "searching for hidden doors" at room walls before the one spot that mattered (a corridor square next to the hidden corridor). A hidden corridor (44,13) on Dlvl 2 was found only at run 38, after a one-off goto_search.py.
- Cause: my heuristic; the game hides corridor and door squares, and the observation gives no hint. The SDK cannot fix this; a real search command (`s` with a count, e.g. `n20s`) would at least save calls.

## Running total
- nhsdk run calls: about 46 (character 1: 27 runs; character 2: about 19 runs, including helper probes and one-offs).
- Character 2 alive at the end, Dlvl 2, XL1, turn 1998, HP 15/15, stuck in a shop at the top-left of Dlvl 2.
