# hk2 friction log

## 1. Creation: fallback pick closed the episode (run 1 of creation)
- Trying: finish creation with a script that picks the first selectable row when my preferred row is not found.
- Went wrong: at the "Do you want a tutorial?" menu my "Wizard" lookup failed (that menu has no Wizard row), so the fallback selected row 1, "Yes, do a tutorial". The episode closed at once: `[episode closed]`. The character was lost (no playable run).
- Cost: 1 `nhsdk run`, plus a restart (`nhsdk start hk2`) and a character that never played.
- Cause: my own script (a fallback rule). The SDK/game did what CLAUDE.md warns: "Choosing the tutorial closes the episode". Nothing in the SDK stops a `select` on a prompt that has a dangerous first row.
- Fix: never fall back to a default row. lib.pick_first only selects an explicit preference; it stops with a printed menu otherwise.

## 2. Menu text vs row text (quiet, cost one run)
- Trying: find the Wizard row by substring in `game.text()`.
- `game.text()` prints `"<key> - <text>"` (e.g. `w - a Wizard`) and `Row.text` is `"a Wizard"`, so exact-match needs article stripping. I first matched "Human" against `h - human` lowercase and it silently found nothing (step 2 of the run stopped without selecting; no harm, but one run wasted).
- Cause: SDK/format (row text is lower-case and carries articles; nothing in the docs says so).
- Fix: lib.pick_row normalises case and drops "a "/"an ".

## 3. Travel: `_` prompt and leftover menus (SDK/interface, ~3 runs)
- Trying: travel to a map square with `game.press("_")` then answer the position prompt.
- Went wrong: a run that ended mid-travel left the game at a MenuNeed "Where do you want to travel to?" (mode none). The next `game.press("_")` raised `InvalidAction: game refused {'key': 95}: kind`. Also my first travel() only answered when `need.kind == "position"`, so a stray prompt was silently skipped.
- Fix: travel() cancels any non-command need first, presses `_`, answers with `game.act({"position":[x,y],"mod":0})` via game.position, then cancels leftover prompts until a KeyNeed or AckNeed.
- Cause: interface (the travel prompt is a menu-type need after a run ends in it; nothing in the guide says so).

## 4. No map helpers: exploring cost the most (SDK, ~8 runs)
- Trying: get from the arrival room to '>' without hand-walking.
- Went wrong, in order: (a) a frontier BFS that treats only '.' and '#' as walkable found "no frontier reachable" because the kitten stood on a corridor square ('f' is not in the set); (b) corridor walls are never drawn, so every corridor square touches blank rock and "frontier" matched everything, so the script walked one step per travel; (c) my visited-target set marked squares done before reaching them, so the explorer declared "no unvisited frontier" with the map half unexplored; (d) the hero stands on '>' and hides the glyph, so `find_char(obs,">")` returned nothing and the script walked off looking for it.
- Cost: about 8 `nhsdk run` calls and a lot of reasoning.
- Cause: interface (no path or explore helper in the SDK, and the screen does not mark walls on dark corridors). The game itself is fine.
- Fix: lib.frontier (BFS, BLOCK = " -|", min_dist), a DONE set that counts a target after two tries or on arrival, STAIRS memory for the hidden '>'. Helpers in bots/hk2/lib.py.

## 5. Hunger with no food (game rule I did not know)
- Trying: explore with a wizard. Wizards start with no food except what they find.
- Went wrong: the status line reached `hunger:Fainting` at turn ~944 ("You faint from lack of food"). Cause: I killed newts and jackals and never ate them, and my script did not look at hunger.
- Cost: 1 run. Fix: prayed (`#` then `pray`, then `y`): "Your stomach feels content." Prayer timeout now ~1000 turns, so I need food found in the dungeon. I picked up a cram ration on Dlvl 2 and ate it when Hungry on Dlvl 3. The script now eats from pack (lib.eat_from_pack) when the hunger field is set.

## 6. Hero on stairs hides '>' (SDK screen reading)
- See 4(d). Fix: remember the stairs square in the script, press '>' there.

## 7. Closed doors stop travel (game/SDK)
- Trying: travel through a corridor door.
- Went wrong: travel stopped with "That door is closed." and the script looped.
- Fix: lib.adjacent_doors + open_door ('o' + direction, kick '^D' if "locked"). Not yet tested on a locked door.

## 8. Fight loop on a square that never resolves (my script / game)
- A monster letter at (37,5) on Dlvl 3 kept showing as adjacent for 6 passes. Fix: FIGHTS counter, gives up on a square after 4 attacks. I did not work out what the glyph was.

## 9. Startup and creation (see entry 1 and 2)

## 10. Death on Dlvl 4 (my script, not the game)
- The script's FIGHTS guard gave up on a square after 4 attacks. A cave spider was still adjacent there. HP was 17/22, the next pass saw no foe in the list, and the "low hp" rule (HP < 50%) did not trigger until about 1/22, so the rest ran: `20s` for six passes while the spider bit. The death message: "killed by a cave spider", after 1988 moves.
- Cost: this character. The cause was a rule I wrote in the script, a give-up that dropped a live adjacent enemy from the fight list. The game and SDK did what they should.
- Fix for character 2: no resting while any hostile is adjacent; no give-up on adjacent monsters; use force bolt at HP under 60% instead of giving up; rest only when nothing is in view next to the hero.

## 11. Character 2 dies on Dlvl 1 of starvation with jackals (my script, two bugs)
- Status text is padded: `status_text("hunger")` returns `"Weak     "`, so `hunger in ("Weak", "Fainting")` never matched and the script never prayed when Weak. In character 2 it ate nothing (no food) and kept walking the level. Fainted at T~2090, jackals finished it. The pad shows in the screen line too ("hunger:Hungry   ").
- Fix: `.strip()` on every status value. Also the trailing spaces broke the status comparison in my fight code only if I had used it; I now strip.
- Cause: my script (no check on the padding). An SDK note would help: status_text should strip, or document the padding.
- Cost: character 2's life; about 8 `nhsdk run` calls.
- Also: a Wizard with no food starves by about T 1500-2000 unless it prays or eats corpses. Prayer timeout starts ~300 and a prayer resets it to ~50-1000. Plan: eat corpses of safe kills; pray when Weak.

## 12. Door detection for dark rooms (SDK-free, my code)
- A '+' next to a dark room's wall with blank squares around it was not seen as a door, so travel stopped at "That door is closed." 3 passes lost. Fixed by treating a '+' with at most one floor neighbour as a door (a spellbook has floor on most sides).
- An "open" door drawn as '|' in a horizontal wall was blocked by my BFS, so the room exit was not found (frontier "no unvisited frontier" on a lit room). Fixed in lib._walkable.
- A '+' spellbook on the floor triggered "You see no door there." every pass (~15 wasted passes). Fixed with NO_DOOR.

## 13. Character 3: starvation again; prayer refused; force bolt refused when Fainting (game rules I did not know)
- Hunger went Hungry at T~1000 and Weak/Fainting at T~1100 with no food in pack (the only food I ever found was one cram ration on character 1's Dlvl 2; I had not eaten any newt or jackal corpse).
- My prayer at Fainting (T~1000, first prayer of the game) returned "You feel that Thoth is displeased." (transcript). Hunger was not fixed. Game rule I did not expect: a prayer can fail this early. Prayer timeout is not the only check (Luck or the timeout value at start may be higher than I assumed). Lesson: do not count on prayer as the food plan.
- Force bolt failed with "You are too hungry to cast that spell." when Fainting. Game rule: a spell needs nutrition; a hungry hero cannot cast. Not an SDK issue.
- Cost: character 3's life; ~3 runs.
- Fix for any future character: eat fresh safe corpses right after kills while the hero is Not hungry (newts, jackals, rats, lichens, red mold are fine to eat; check with ':' first), pick up any cram/food ration seen, and do not walk past '%' items on a Wizard.

## 14. Stairs: one run can chain levels (SDK-free)
- My explorer returned to the shell after each '>', costing a run per level. Changed to `MAX_LEVELS = 3` in step3_explore.py: it resets its per-level sets and keeps going. This saved runs, but it also kept the hero moving while hungry; the hunger check still runs each pass.
