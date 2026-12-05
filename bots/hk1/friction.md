# hk1 friction log

Each entry: what I was doing; what went wrong; runs it cost; cause (SDK/interface vs game); what I did.

## 1. Character creation: picking "Valkyrie" by text (run 5-ish, 1 failed run)
- Trying: select the Valkyrie role from the race menu by text.
- Went wrong: `InvalidAction: game refused {'menu': 'm3', 'commit': [[1, -1]]}: kind`.
  My text match hit the non-selectable header row `Valkyrie <race> female <alignment>` (r=1, selectable=False).
- Runs: 1 failed (plus 2 diagnostic runs to see the rows).
- Cause: my code. But the interface makes it easy: `menu_rows()` returns headers and blanks too, and the header text contains the role name. Filter on `selectable` (suggest `menu_rows()` only returning selectable rows, or a `find_row(text)` helper).
- Fix: `game.menu_rows()` filtered with `r.selectable`; match exact row text.

## 2. Character creation: the menu sequence is not documented
- Trying: know which menus appear and in what order.
- Learned by running: `n` at the first YnNeed -> role menu (c4, 'a'..'v' keys) -> race menu (c5, 'human'/'dwarf'/'Random' with keys 104/100/42; the role is female-forced) -> alignment menu -> "Yes; start game" (m5, mode one) -> "Do you want a tutorial?" menu with "No, just start play". Each one is a MenuNeed with mode 'one'.
- Runs: 0 extra beyond the above.
- Cause: documentation gap, not a bug. learnings/character-creation.md only covers the first and last steps. I wrote this down in lab_log.md.

## 3. First dive script: one step per iteration in corridors (run 10)
- Trying: explore dlvl 1 with a BFS to the nearest frontier, then descend.
- Went wrong: a corridor square is always next to unknown rock ' ', so every corridor square counted as a frontier. The hero stepped one square per iteration and then the BFS picked the next one. After 300 iterations it had covered very little.
- Runs: 1 run of 300 iterations mostly wasted.
- Cause: my algorithm, but the SDK map gives no way to tell unknown rock from unexplored floor. Fix in my lib: a frontier must be a walkable square the hero has not stood on (`visited` set, reset per level).

## 4. Locked door stalls a dive (run 12)
- Trying: walk through a '+' door on dlvl 2.
- Went wrong: the move into the door gave `This door is locked.` with no turn passing; my loop re-planned the same path and stopped after 40 iterations ("no turn progress").
- Runs: 1 run.
- Cause: the game (locked doors need kicking; NetHack rule) plus my unawareness. CLAUDE.md does not mention locked doors or kicking. Fix: `kick_locked_door()` in lib.py sends `^D` then the direction (KeyNeed direction).

## 5. Lycanthropy from a wererat (run 14-15)
- Trying: dive through dlvl 5 with a melee loop.
- Went wrong: I fought an 'r' that was a wererat; the hero became "Agent the Wererat" (title), HP 6/6, status had no experience-level, and "You can't open anything -- you have no hands!" appeared when the dive tried to open a door.
- Runs: 1 run (plus 1 to cure).
- Cause: the game (wererat bite = lycanthropy). Not in CLAUDE.md or learnings. Fix: `pray()` (a major trouble) cured it on the first try: "You feel purified. You return to human form!". I should have avoided 'r' or prayed sooner.
- Interface note: while polymorphed, the status line drops `experience-level` (and shows HD instead). My `int(status(...) or "1")` hides this; the END line printed `xl=None`.

## 6. Eating: the only food ration went down at turn ~1000 (run 16-17)
- Trying: keep the hero fed.
- Went wrong: after eating the one food ration I had no food. "Hungry" came back; my loop tried `e` each iteration and got "You don't have anything to eat." with no turn passing, so iterations were wasted. The food-on-map walk did not find corpses in time.
- Prayer fixed hunger at turn 1686 ("Your stomach feels content.") but only ~500 turns after the first prayer.
- Runs/iterations: about 17 wasted iterations; then death (see 7).
- Cause: my play (no food plan) plus a game rule (Valkyrie's start kit has one ration). Lesson: eat fresh corpses of safe kills whenever not Satiated; keep an eye on the hunger status early.

## 7. Death from fainting while fighting (run 20, character 1 dead at turn 2679, dlvl 6, XL 5)
- Trying: keep diving at dlvl 6 while exploring.
- Went wrong: hunger went Hungry -> Weak -> Fainted. My dive never prayed for Weak (prayer is only triggered by low HP), and my "no food" branch just waited 100 turns. Fainted next to a 'P' and a 'q'; HP went to 0. "episode closed".
- Cause: my play (no food plan, no Weak check). Game rule: Weak is a major trouble that prayer fixes if the prayer timeout allows. The prayer timeout is unknown to the agent (the SDK shows no prayer timeout), so Weak should trigger a prayer only after a long gap.
- Fix for next character: pray when Weak and at least ~1000 turns since the last prayer; eat corpses of every safe kill when not Satiated.

## 8. Statues shown with monster letters (run 18-19)
- Trying: fight adjacent monsters on dlvl 6.
- Went wrong: several 'C' glyphs were statues ("You see here a statue of a plains centaur."). My fight loop kept stepping into them, and the walk stopped at once because an "adjacent monster" was there. Runs 18/19 wasted most iterations (about 200 turns).
- Cause: interface. The cell gives `char`/`color`/`style` only; a statue looks like the monster letter (same colour). No SDK helper says which is which. Workaround: `STATUES` set in lib.py, added when a step's messages contain "statue" or "harmlessly"; those squares are passable for BFS and skipped for fighting.
- Suggest: the SDK could expose a flag or a `describe(x, y)` (farlook `;`).

## 9. Dive loop stops on hunger/fight loops; not a single exception (cross-cutting)
- The helper loop never raised InvalidAction after the first menu bug. Exceptions: none in dive.


## 10. Character 2: a '@' next to the hero was not treated as a monster (run 26, death)
- Trying: keep the dive loop going on dlvl 3 at XL 4 (26/38 HP).
- Went wrong: I had excluded '@' from `fightable` (to avoid attacking shopkeepers). A hostile '@' (an elf or other human-form monster) stood next to the hero. `walk_path` only stops for `fightable` monsters, so the hero kept walking while being hit, and died 5 iterations later at turn 3892.
- Runs: 1 run (run 26). Cost: the character.
- Cause: my code, but it shows an interface gap: the screen gives no way to tell a peaceful '@' from a hostile one. The game itself asks "Really attack?" for peacefuls, so attacking '@' with the settle-'n' guard is safe; I should have kept '@' fightable.
- Also: `walk_path` ignores HP during a walk of up to 25 steps. I should break out of walks when HP drops.

## 11. Shop door and shopkeeper (run 23-24, not a failure)
- The dive walked into a shop door on dlvl 2 ("You do not owe Nenagh anything."). Nothing bad happened, but the shopkeeper '@' was in the way for many iterations. Not a helper bug; noting it.

## 12. Eating prompt choice mismatch (run 23)
- Trying: eat the food ration when Hungry.
- Went wrong: `eat()` said "no food: What do you want to eat? [d or ?*]". The YnNeed had `choices` = None or the check failed on the prompt text, so the 'd' was not sent. Fixed: answer the letter when the prompt contains "eat" and the choices allow it.
- Runs: 1 (run 23).
- Cause: my helper; the prompt format "What do you want to eat? [d or ?*]" is the game's standard.


## 13. Character 3: starvation again, and a prayer that failed (run 36, death at turn 3412, dlvl 3, XL 5)
- Trying: keep diving; hunger was handled by eating and corpses.
- Went wrong: eating a fortune cookie and a ration was not enough. "Weak" at turn 3298; my loop prayed, but a wererat bit the hero three times during the prayer ("The wererat bites!" x3, "You feel feverish") and the reply was "You feel that Tyr is displeased." (prayer did not fix hunger). Then "You don't have anything to eat.", fainted, dead at turn 3412.
- Cause: mostly my play: no food plan beyond the start ration, and I kept fighting in a corridor with a wererat. Possible reason for the failed prayer: I cannot see the prayer timeout or my alignment/luck. Earlier fights on this character may have hit peacefuls (the game normally asks "Really attack?", which my settle() answers with 'n'), but I did not check the messages, so this is a guess.
- Runs: 1 (run 36), plus the run that ended in a dead end (see 14).

## 14. The "time did not change" scare was my bug, not the SDK (runs 31-35)
- Trying: find out why the dive made 41 "explore 1" iterations with the turn stuck at 3061.
- Thought at first: the SDK's `status("time")` or the moves were not registering.
- Found with a debug script (run 35): searching ('s') advanced the turn normally, and 'h' into a magenta '%' was refused. The real cause was my HP gate in `walk_path`: at HP 17/42 the walk stopped before stepping, so no move, no turn, and the loop repeated. Fixed: the walk now stops only when HP drops during the walk, and a rest step handles low HP.
- Runs: 5 (runs 31-36 include the fixes). Cause: my code.

## 15. Stale messages (run 34-35)
- `game.obs.messages` kept showing "You kill the baby purple worm!" across six `press`-free walk attempts where nothing happened. Messages persist until the next action that produces messages. So a message check after a step does not prove the step happened; compare the turn or the hero position.
- The `obs.seq` counter did advance on each `press`; I did not use it, but it would tell a fresh snapshot apart.

## 16. Pet swaps look like attacks (run 29-30)
- Trying: fight adjacent monsters on dlvl 1.
- Went wrong: 158 "fight" iterations on dlvl 1. The pet (kitten/little dog) is drawn with the same letter as hostile monsters, and moving into it swaps places, so the fight loop kept "attacking" it. Each swap passes a turn, so the loop looked busy.
- Fix: if a fight step moved the hero without a statue message, treat it as a pet swap and ignore pet letters 'f','d','u' for 4 iterations (`PET_SKIP`).
- Cause: interface. The screen cannot tell a pet from a hostile monster. An SDK helper for "is this my pet?" (or the pet's position) would help. NetHack has no separate glyph for pets in this view.

## 17. Corridor exploration was one square per iteration (run 33-34)
- Fix: the explore branch replans up to 15 times per iteration, so corridors go in bursts. Not an SDK issue; noting because the loop budget per run goes fast.
