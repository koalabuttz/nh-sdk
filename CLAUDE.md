# NH-SDK: playing NetHack by writing code

You are here to play NetHack by writing Python programs that play it, running
them against a live game, and improving them as you learn. Start small, get a
character into the dungeon, and build from what you see.

The game is NetHack 5.0 and it is the source of truth. It is very well tested.
If something does not work, question your assumptions and the SDK before the
game. Design notes and decisions are in `doc/nh-sdk/design.md`.

## First-time setup

```sh
pip install -e 'sdk[check]'     # the nhsdk package and mypy
nhsdk build                     # build the agent game and stage its data (a few minutes)
nhsdk new mybot                 # bots/mybot/ with lab_log.md and script.py
nhsdk start mybot               # start mybot's game in the background
```

Bot names are letters and digits. Ask the user for one; if they have no
preference, pick one.

## The loop

1. **Look.** `nhsdk state mybot` prints what the player sees and what the game
   is waiting for.
2. **Write a script** in `bots/mybot/`. Keep each script to one task.
3. **Run it.** `nhsdk run mybot bots/mybot/task.py`. The script must pass
   `mypy --strict` first; if it does not, the game is not touched. The check
   covers every module the script imports from its folder too, so a shared
   `lib.py` must be typed as strictly.
4. **Look again**, write what you learned in `bots/mybot/lab_log.md`, and
   improve the script.

Read `learnings/` before your first script: earlier bots died relearning
the starting kit, food, prayer timing and the Gnomish Mines
(`learnings/survival.md`).

The game waits at the same prompt between scripts. NetHack is turn based:
nothing happens while you think.

A script is a module with a typed `main`:

```python
from nhsdk import Game, settle, travel_to


def main(game: Game) -> None:
    print(game.screen())
    if not game.at_command:
        r = settle(game)            # clear --More--; stops at any question
        if not r.ok:
            print(r)                # a question is open: answer it yourself
            return
    game.count("s", 5)              # search five times (not next to a hostile)
    print(game.last)                # what that did: time, moves, messages
    r = travel_to(game, "<")        # walk to the up staircase
    print(r.reason, game.obs.hero, game.obs.stats.hp)
```

Start with short scripts that do one thing. A long script that fails halfway
wastes more time than five short ones.

## The raw tier: `nhsdk.Game`

Every action blocks until the game waits on the player again, then
`game.obs` is a full, fresh snapshot.

| What the game wants (`game.need`) | How to answer |
|---|---|
| `KeyNeed` kind `command`, `key`, `direction` | `game.press("h")`, `game.keys("hhjj")`, `game.press("^D")` for control keys; `game.count("s", 20)` types `20s` |
| `YnNeed` (yes/no and item-letter prompts) | `game.press("y")`; `game.count("d", 3)` for counted answers; `need.choices` lists the legal keys when restricted; at an item prompt `need.letters` lists the offered item letters and `game.select("d")` picks one |
| `MenuNeed` | `game.select("Valkyrie")`, `game.select("a")` or `game.select([row, ...])`: a row by its text, its letter, the row itself or its id; `game.select([])` selects nothing; `game.menu_rows()` lists the rows: `row.letter` is the item letter (`"d"`), which `row.text` does not include, and headers have `selectable` False |
| `AckNeed` (`--More--`, text windows) | read `game.text()`, then `game.ack()` |
| `LineNeed` kind `line` or `extcmd` | `game.type("pray")` |
| `PositionNeed` (travel, farlook, targeting) | `game.position(x, y)` or move the cursor with `game.press(...)` |
| any | `game.cancel()` escapes; `game.act({...})` sends any raw wire action |

A key answers whatever the game is asking. At a yes/no prompt a `y` meant as a
diagonal step says yes. `game.keys("yyyy", stop_at_prompt=True)` stops before
sending a key to a question that opened during the call.

`select` by text is case-insensitive, ignores a leading article, and needs the
text to name exactly one selectable row (an exact match wins). Otherwise it
raises `ChoiceError`, whose `choices` lists the rows, and sends nothing.

### What did that do?

After every action, `game.last` is an `Outcome` for that call:

- `took_time`: the game's own answer to "did that use game time" (True,
  False, or None if the game is not back at the command prompt). Use it rather
  than the turn counter: a Fast hero sometimes acts without the counter
  moving.
- `moved`, `hero_before`, `hero_after`, `turns`, `hp_change`, `before` and
  `after` (typed status, see below).
- `messages`: every message the call produced, in order (free lines left
  out, see below).
- `quiet`: no time, no movement, no message. The game most likely refused the
  action (a wall, a peaceful monster in the way, nothing to pick up). Look at
  `messages` and `need` before trying again.
- `need`: what the game is waiting for now. `print(game.last)` prints all of
  it on a few lines.

For a span of several calls, `m = game.mark()` then later `game.since(m)`.

`game.log` keeps every message shown while your script runs (it starts with
the messages on screen when the script connects), each with a sequence
number. `game.log.cursor` is the number the next message will get,
`game.log.since(n)` returns the messages numbered `n` and later, and
`game.log.last(10)` the newest ten. To read what an action said, take
`c = game.log.cursor` before it and `game.log.since(c)` after: `last(n)`
returns older messages too when the action printed fewer than `n`. Use the
cursor, not the turn counter, to tell new messages from old ones: one turn
can print many messages and many actions take no turn.

`since` and `last` leave out free lines, which say nothing about what
happened: the answers to free looks (`look`, `here`, a raw `;` or `:`) and
the prompts the game prints while it waits for a map position ("Where do you
want to travel to?", "Pick a monster, object or location."). Each
`LogMessage` has a `source` (`"game"`, `"look"`, `"prompt"`, `"ending"`);
pass `free=True` to get every line. `game.obs.messages` is the screen's
message line as it stands, so after a travel it can still show the travel
prompt although the game is back at the command prompt: the last line of
`game.screen()` says what the game is waiting for.

### Reading the screen

- `game.screen()`: messages, the map with a column ruler and row numbers,
  status, what the hero stands on when it is not floor ("Under the hero:
  >"), any text window or menu the game is waiting on (the inventory, the
  `^O` overview), and what the game is waiting for, as text. Each map row starts with its `y` in three
  characters (` 5 `), so a character's index in that line is its `x` plus
  3. Read coordinates from `obs.rows()`, `obs.find()` or `obs.cell()`.
- `game.obs.stats`: the status lines as typed values: `hp`, `hp_max`, `pw`,
  `pw_max`, `ac`, `xl`, `time`, `gold`, `depth` (from `Dlvl:N`), `level`,
  `hunger` (`"Hungry"`, `"Weak"` ... or None), `encumbrance`, `strength`
  (text, such as `"18/50"`), `dexterity` ... `charisma`, `alignment`, `title`.
  `game.obs.status_text("hitpoints")` and `game.obs.status` give the raw text.
- `game.obs.hero`: the `(x, y)` of the hero: where it is drawn, or, inside
  a vapor cloud that hides it, the cursor at a command or direction prompt.
- `game.obs.rows()`: the map as 21 strings of 80 characters, `[y][x]`.
- `game.obs.cell(x, y)`: a `Cell` with `char`, `color`, `style`, `frame`;
  `x` is 0..79 and `y` 0..20, and anything else raises `IndexError`.
- `game.obs.find("@")`: every `(x, y)` showing a character. The map shows
  the top thing on a square, so stairs under the hero, a monster or an
  object are not found this way; `game.obs.find(">", terrain=True)` matches
  what the hero remembers under them instead.
- `game.obs.terrain(x, y)`: the remembered terrain under whatever is drawn
  at a square (or a trap the hero has seen there), as the game's `#terrain`
  command shows it; the displayed cell where nothing covers it.
  `game.obs.under_hero` is its character under the hero: `">"` when the
  hero stands on the down stairs. Not available while hallucinating,
  stunned, confused, engulfed or underwater (the game refuses `#terrain`
  then too); `here(game)` still works.
- `game.obs.fact(x, y)` and `game.obs.where(Fact.PET)`: what the display knows
  about a cell that its letter does not say: `Fact.HERO`, `Fact.PET`,
  `Fact.STATUE` (a statue drawn as a monster letter), `Fact.PILE` (more than
  one object), `Fact.DETECTED` (a monster seen by detection or telepathy),
  `Fact.DOOR` (a door or doorway: an open door is drawn `|` or `-` like a
  wall and a doorway `.` like floor, and only this fact tells them apart).
  Whether a monster is peaceful is not a display fact: farlook (`;`) tells
  you.
- `game.obs.messages`: the messages shown at this point.
- `game.obs.conditions`: status conditions such as `Blind` or `Stun`. It is
  a sequence of `StatusValue`, and `in` takes the name, any case:
  `"Blind" in game.obs.conditions`, or `game.obs.has_condition("blind")`;
  `conditions.names` lists the texts.
- `game.obs.shop`: None, or a `ShopInfo` while the hero is in a shop: `owner`,
  `kind` ("general store"), `unpaid` (items `Iu` lists, with `cost`),
  `unpaid_total`, `fees` (usage fees the shopkeeper announced), `owes` (their
  sum), `bill_known`. It comes from what a player reads: the entry message
  and `Iu` (free, read for you when a message mentions money or unpaid
  goods; `shop_bill(game)` reads it on demand). Leaving is inferred (no
  message when nothing is owed): by changing level, standing outside the
  door on the street side, or "You stole ..."; a teleport inside the level
  is not noticed. Whether the shopkeeper is peaceful is a farlook question.
  Never dig down, kick doors or pick up gold inside a shop without paying:
  see `learnings/survival.md`.
- Typed accessors for `mypy --strict` scripts: `game.hero` (x, y),
  `game.hp`, `game.hp_max`, `game.turn`, `game.depth` are never None (they
  raise `LookupError` when the status does not show them); `game.last` is
  never None (an empty outcome before the first action) and
  `game.last.spent_time` is a plain bool. Use these instead of
  `assert x is not None` lines.

If the game refuses an action it raises `InvalidAction` with a code (`kind`,
`range`, `stale`, `incomplete`, `schema`, `choice`). No turn passes and the
same request is still open, so you can try again; the error text names what
the game is waiting for (usually a key was sent while a question is open).
When the episode ends, actions raise `GameOver`. So do they once the hero has
died and the game asks "Do you want your possessions identified?" (`game.dying`
is True): call `finish(game)`, which answers those questions and returns the
ending.

Keys use NetHack's default bindings with the number pad off: `h j k l y u b n`
move, capitals run, `.` waits, `s` searches, `,` picks up, `i` shows the
inventory, `#` opens an extended command, `S` saves. In NetHack 5.0 `i` is a
pick-one menu (picking an item offers actions on it), not a display, so
`settle` stops at it; read it with the `inventory` helper, or
`game.menu_rows()` then `game.cancel()`.

Two things the game does that look like the SDK misbehaving:

- `F` (fight), `m` (move without picking up or fighting), `G` and count
  digits are prefixes. After one the game is back at a `command` prompt,
  not a `direction` prompt, with `took_time` False; the next key is the
  direction or command they apply to: `game.keys("Fh")` fights to the west.
- `s` and `.`, counted or not, are refused with no time passing while a
  hostile monster you know of is next to you ("You already found a
  monster.", "Are you waiting to get hit?"), and the game prints that
  message only the first time in a row, so a resting loop can spin silently
  while it is bitten. Deal with the monster, or force it with the `m`
  prefix: `game.keys("ms")`.

## Helpers: `from nhsdk import settle, travel, travel_to, look, here, inventory`

A few short functions for things that cost earlier agents the most time. Each
is a handful of raw calls (read `sdk/nhsdk/helpers.py` and copy one when it
does not fit), none decides how to play, and none runs unless you call it.
Each returns a `Result`: `ok`, a `reason`, the `outcome` of everything it
sent, and `text` for the ones that read something.

| Helper | What it does | Reasons |
|---|---|---|
| `settle(game)` | Acknowledges `--More--` and display-only windows until the command prompt. Never answers a question | `done`, `prompt` (see `result.need`), `limit`, `closed` |
| `overview(game)` | Reads the `^O` dungeon overview and parses it: `result.overview.branch` (the branch you are in, such as "The Gnomish Mines"), `.in_mines`, `.here`, `.branch_stairs("mines")` (depth and link of every branch staircase seen), per-level notes. Do not match "Mines" in the raw text: "Stairs down to The Gnomish Mines." is printed on a main-dungeon level. Free | `done`, `not_at_command` |
| `finish(game)` | After death: answers the end-of-game questions with `n`, reads the tombstone, returns `closed` with the ending as `text` (`game.ending`). Does nothing for a living hero (`alive`). `nhsdk run` calls it for you | `closed`, `alive` |
| `shop_bill(game)` | Reads the bill now (`Iu`, free) and returns `result.shop` | `done`, `not_found` (not in a shop), `not_at_command` |
| `travel(game, x, y)` | The `_` travel command to a square; the game finds the path | `arrived`, `door` (a closed door is in the way; `result.blocker` is the door), `blocked` (a monster or boulder is in the way; `result.blocker` is your pet when it was the pet), `trap` (the only way on the map leads over a trap you have seen: the game's travel never steps on one, and says nothing; `result.blocker` is that trap, so `look` it, or step round or over it with `m`+direction yourself), `stopped` (moved, stopped short: call again or look), `no_progress` (did not move; a turn may have passed), `prompt`, `not_at_command`, `closed` |
| `travel_to(game, "<")` | Travel to a map feature by its symbol (`<`, `>`, `_`, `{`, ...), found by the game, even under an object or under the hero. Doors, walls and floor are never matched (`not_found`): find a door with `obs.where(Fact.DOOR)` and use `travel`; with several, the first in screen order from the cursor (`result.target`) | as `travel`, plus `not_found` |
| `look(game, x, y)` | Farlook (`;`) at a square; free, takes no time | `done` with `text`, `prompt`, `not_at_command` |
| `here(game)` | What is here (`:`); free | `done` with `text`, `not_at_command` |
| `inventory(game)` | Reads the `i` menu and closes it; free | `done` with `rows` (each has `letter` and `text`) and `text` (the list as shown) |

Travel stops for the same reasons a player's travel stops: a monster comes
into view, a door, a message. `stopped` is not failure; look at
`result.outcome.messages`.

Travel never opens a door: the game skips its automatic door opening while
running or travelling (`src/hack.c`, `test_move`), so travelling again into a
closed door stops at it every time. On `door`, step into the door with its
direction key, which opens it ("The door opens.", or "This door is locked.",
then kick it or go round), and travel again. On `blocked`, a pet usually
swaps places on the next try ("You stop. Your little dog is in the way!" is
a 1-in-7 roll); a peaceful monster or a boulder does not move.

`no_progress` means calling again will do the same thing: when the game
knows no way to the square (unexplored, or behind a door or boulder it has
not reached), the hero stands still and a turn passes, often with no message
at all.

## Sessions, saving, death

- `nhsdk start BOT` restores the bot's saved game if it has one, otherwise
  starts a new character. Character creation is ordinary menus; see
  `learnings/character-creation.md`.
- `nhsdk start BOT --seed N` starts a new game from a seed. The same seed and
  the same actions give the same game, and a level is built from the same
  random numbers whenever and however you reach it (monster difficulty still
  follows your experience level). A saved game keeps its seed. Use seeds to
  compare two versions of a script on the same dungeon.
- `nhsdk stop BOT` saves the game (`S`) and ends the session. It must be at a
  command prompt. `nhsdk stop BOT --abandon` ends it without saving.
- Restoring removes the save: a character has one life, as in NetHack. When
  the hero dies the game asks a few questions ("Do you want your possessions
  identified?" and so on; `finish(game)` answers them `n`, because `q` or
  Escape skips the tombstone, and `nhsdk run` calls it when a script ends
  with the hero dying), then shows the tombstone and "Goodbye" in a text
  window. Once that is acknowledged the episode closes. Its words go into
  `game.log` and `game.ending` ("Tombstone: Agent, 0 Au, killed by a
  jackal", "You died in ..."), `nhsdk run` and `nhsdk state` print them, and
  the next `nhsdk start` makes a new character. When the tombstone was
  skipped, `game.ending` holds the last command's messages instead ("The
  jackal bites!", "You die...").
- Each run is a fresh process, so a script that keeps state in a file
  (a prayer timer, a map) must notice when the character changes.
  `game.character` is an id that is new for every new character and kept
  across save and restore; `game.seed` is the seed, or None. Store the id
  with your state and start over when it differs:

  ```python
  state_file = Path(__file__).with_name("state.json")
  state = json.loads(state_file.read_text()) if state_file.exists() else {}
  if state.get("character") != game.character:
      state = {"character": game.character}   # a new character
  ```
- In a benchmark run (`nhsdk state` says "Benchmark run: life N of M"),
  the run starts every life for you: the character is already a Valkyrie at
  the first command prompt, `nhsdk start` and `nhsdk stop` are refused,
  `game.seed` is None, each life ends at the turn cap (shown in
  `nhsdk state`), and when a life ends the next one starts by itself. Use
  `nhsdk state` and `nhsdk run` as usual; `game.character` tells the lives
  apart. Saving with `S` is allowed and the life carries on.
- A session that is killed (the 5-hour usage limit stops the agent, a crash,
  a reboot) is not saved: the character is gone. `nhsdk state` and `nhsdk
  start` say so ("the session died without saving") instead of silently
  starting over. Save with `nhsdk stop BOT` before a long pause.
- Every `nhsdk run` is logged to `.nhsdk/bots/BOT/runs.jsonl` (script, turns,
  depth, actions, errors); `nhsdk runs BOT` counts them and lists the last
  ones, so a lab log can quote exact numbers. `nhsdk score` shows each
  life's seed.
- `game.obs.messages` no longer carries the "Where do you want to travel to?"
  prompt lines once the game is back at the command prompt (they stay in
  `game.log` with `source="prompt"`).
- Only one script controls a bot at a time. A new connection (including
  `nhsdk state`) takes over from the previous one.
- `nhsdk run` stops a script that sends 500 actions in a row without any game
  time passing (`RunawayLoop`, exit status 3). That is almost always a loop
  repeating a refused action. Change it with `--max-idle N`.

## Knowledge

- `learnings/`: what agents and people have verified in play. Read it before
  you plan. It is read-only for bots: write what you learn in your lab log,
  and a person moves a lesson here once it has been checked.
<!-- wiki:start -->
- `wiki/`: a reference on NetHack 5.0, written from the game's source:
  monsters (`wiki/monsters/index.md`, one line each, and a page per class),
  items (stats tables and how potions, scrolls and wands work), roles and
  starting kits, the dungeon's branches, and mechanics (prayer, hunger,
  Luck, combat, Elbereth, shops, status effects). Start at
  `wiki/README.md`; `grep -ri "floating eye" wiki/` finds a topic. It is
  read-only: put what you learn in your lab log.
<!-- wiki:end -->
- NetHack's own help is in the game (`?`) and in `doc/Guidebook.txt`.

## When the SDK gets in your way

Note in your lab log what burned your time. That is how the SDK grows: helpers
are added only for problems seen in real runs. If you find an SDK bug, work
around it with `game.act(...)` and report it in one line:

```sh
nhsdk bug-report --bot mybot "select('Yes') picked the wrong row at the Is this ok? menu"
```

A person reads `reports/inbox.md` and decides what to fix. Then carry on.

Known: choosing the tutorial at character creation closes the episode; answer
"No, just start play". Cancelling any character-creation menu (Escape,
`game.cancel()`) also closes it, as in NetHack; pick a row instead.
