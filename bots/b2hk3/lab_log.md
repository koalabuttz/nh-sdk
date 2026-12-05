# hk3 lab log

Notes from each session: what you tried, what happened, what to try next.
Record what burned time, so the SDK and the knowledge base can improve.

## Lives so far (approximate; I did not keep a per-life record until life 3)

- Life 1 (Valkyrie, lawful human female, little dog): starved on Dlvl 1 at turn ~3960 after about 3000 turns of broken exploration. Only the starting food ration; prayer fixed hunger once.
- Life 2 (Valkyrie, kitten): the session disappeared right after I piped a run into `head` (SIGPIPE; see below). Then the hero starved on Dlvl 1 at turn ~7095, after a prayer made the god angry ("Thou art arrogant, mortal") and cost an XP level. The prayer gap was not persisted between runs.
- Life 3 (Valkyrie, housecat): "You die from your illness" on Dlvl 3 at turn ~1975. My autopilot ate a floor corpse of unknown age. Fixed: only fresh kills are eaten.
- Life 4 (Valkyrie): starved (Fainted, then killed by jackals while fainted) on Dlvl 4 at turn ~6790. Prayers were on a 1000-turn gap, and hunger came back in ~900 turns, so the gap guaranteed fainting in between.
- Life 5 (Valkyrie): starved on Dlvl 2 at turn ~2977 (1000-turn prayer gap again). Also, the persisted prayer state was not reset for the new hero (a bug in `load_state`, fixed after this life).
- Life 6 (Valkyrie): died at turn ~1822 with HP 28 -> 0 in one iteration while Fainted. Cause: `load_state` bug above meant no prayer was ever made in this life.
- Life 7 (Valkyrie, current, alive at the end of my budget): Dlvl 2, XL 4, turn ~7700, HP 42/42. Prayer every ~800-1000 turns when Weak (Weak -> prayer -> Weak again). Stalled on Dlvl 2: no reachable frontier, so the bot searched ~600 times. Cause: remembered `I` glyphs and a boulder in a one-square corridor blocked my BFS (`I` is not walkable in `lib._walkable`).

## What burned time (SDK / interface)

- `nhsdk run ... | head` closes the session. Piping the run output into `head` killed the process, and the game session went with it (no death recorded). Write output to a file instead. [INTERFACE, cost: 1 life]
- Character creation: the "Is this ok? [yn]" question is a bare menu (`y - Yes; start game`) with no prompt text in MenuNeed. Only the screen header hints at it. [INTERFACE, cost: 1 run]
- The Valkyrie role menu rows are MenuRow objects with `selectable` false for headers; `select([rows[0]])` picked a header and was refused with `kind`. [INTERFACE, cost: 1 run]
- Map glyph ambiguity: pet and hostile monsters are both letters (`d` for jackal and little dog, `f` for kitten and housecat). No way to tell them apart from the glyph; the only signal is the message "You swap places with your X". [INTERFACE]
- Boulders are drawn as "`" here (not "0"). Doors: closed `+` (brown), open door `|`/`-` in brown, walls gray. Colour is the only way to tell an open door from a wall. [INTERFACE]
- Rock is blank (' '), so every corridor square looks like a frontier forever. A BFS "nearest unexplored" explorer oscillated between corridor squares. Fix: remember squares I stood on and skip them as targets. [INTERFACE/SELF, cost: ~800 turns and ~4 runs]
- The hero's own square hides stairs (`>` is under the `@`). A `find(">")` check after stepping on the stairs never fires, so the bot walked off them. Fix: remember stairs positions seen earlier. [SELF, cost: 1 run]
- A ghost (bones level, "Stephan's ghost") is shown as a remembered `I` glyph and as blank rock. Plain `s` is refused with "You already found a monster. Use 'm' prefix to force another search." Use `m` then `s` to search, or attack the `I` square. [INTERFACE, cost: ~1000 turns and 2 runs]
- A rest key next to a monster is refused: "Are you waiting to get hit? Use 'm' prefix to force a no-op". [INTERFACE]
- Diagonal attacks out of a doorway take no turn and print no message. The game gives no error, so the bot retried forever. Had to detect "no turn passed" and back off. [GAME/INTERFACE]
- `game.timeout` is 60 s; a long silent server stall would close the episode. Not seen.

## Game knowledge the bot got wrong

- Prayer at full HP while Weak: the prayer fixed nothing and the prayer timer was reset. The gap I used (1000 turns) was measured per run, so a new process forgot it. Persist the last prayer turn (done in `state.json`).
- Praying at ~850 turns after the last prayer produced "Thou art arrogant, mortal. Thou must relearn thy lessons!" and lost an XP level (Life 1, turn ~6170). [GAME]
- "You die from your illness": eating an old floor corpse (food poisoning). The "eat it?" prompt does not show age. [GAME]
- Starvation: a Valkyrie has one food ration. A character that explores slowly runs out of food by turn ~2000. [GAME]
- Prayer gap guess: I used 300 turns when Weak (hunger is major trouble) and 1000 turns otherwise. The 300 figure is an untested rule of thumb, not verified in this SDK. Life 7 used it with no anger message.
- Gas spore (gray `e`): killing it adjacent explodes for ~10-20 damage. My walk step moved next to one and the pet killed it. [GAME]
