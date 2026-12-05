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
   `mypy --strict` first; if it does not, the game is not touched.
4. **Look again**, write what you learned in `bots/mybot/lab_log.md`, and
   improve the script.

The game waits at the same prompt between scripts. NetHack is turn based:
nothing happens while you think.

A script is a module with a typed `main`:

```python
from nhsdk import Game, KeyNeed


def main(game: Game) -> None:
    print(game.screen())
    if isinstance(game.need, KeyNeed) and game.need.kind == "command":
        game.keys("s" * 5)          # search five times
    print(game.obs.status_text("time"))
```

Start with short scripts that do one thing. A long script that fails halfway
wastes more time than five short ones.

## The raw tier: `nhsdk.Game`

Every action blocks until the game waits on the player again, then
`game.obs` is a full, fresh snapshot.

| What the game wants (`game.need`) | How to answer |
|---|---|
| `KeyNeed` kind `command`, `key`, `direction` | `game.press("h")`, `game.keys("hhjj")`, `game.press("^D")` for control keys |
| `YnNeed` (yes/no and item-letter prompts) | `game.press("y")`; `game.count("d", 3)` for counted answers; `need.choices` lists the legal keys when restricted |
| `MenuNeed` | `rows = game.menu_rows()`, then `game.select([row, ...])`; `game.select([])` selects nothing |
| `AckNeed` (`--More--`, text windows) | read `game.text()`, then `game.ack()` |
| `LineNeed` kind `line` or `extcmd` | `game.type("pray")` |
| `PositionNeed` (travel, farlook, targeting) | `game.position(x, y)` or move the cursor with `game.press(...)` |
| any | `game.cancel()` escapes; `game.act({...})` sends any raw wire action |

Reading the screen:

- `game.screen()`: messages, map, status, and the current request as text.
- `game.obs.rows()`: the map as 21 strings of 80 characters, `[y][x]`.
- `game.obs.cell(x, y)`: a `Cell` with `char`, `color`, `style`, `frame`.
- `game.obs.find("@")`: every `(x, y)` showing a character. The cursor
  (`game.obs.cursor`) is usually on the hero.
- `game.obs.status_text("hitpoints")`, and `game.obs.status` for all fields:
  `title`, `strength` ... `charisma`, `alignment`, `gold`, `hitpoints`,
  `hitpoints-max`, `power`, `power-max`, `armor-class`, `experience-level`,
  `time`, `hunger`, `dungeon-level`, `carrying-capacity`.
- `game.obs.messages`: the messages shown at this point.
- `game.obs.conditions`: status conditions such as `Blind` or `Stun`.

If the game refuses an action it raises `InvalidAction` with a code (`kind`,
`range`, `stale`, `incomplete`, `schema`). No turn passes and the same request
is still open, so you can try again. When the episode ends, actions raise
`GameOver`.

Keys use NetHack's default bindings with the number pad off: `h j k l y u b n`
move, capitals run, `.` waits, `s` searches, `,` picks up, `i` shows the
inventory, `#` opens an extended command, `S` saves.

## Sessions, saving, death

- `nhsdk start BOT` restores the bot's saved game if it has one, otherwise
  starts a new character. Character creation is ordinary menus.
- `nhsdk stop BOT` saves the game (`S`) and ends the session. It must be at a
  command prompt. `nhsdk stop BOT --abandon` ends it without saving.
- Restoring removes the save: a character has one life, as in NetHack. When
  the hero dies the episode closes, and the next `nhsdk start` makes a new
  character.
- Only one script controls a bot at a time. A new connection (including
  `nhsdk state`) takes over from the previous one.

## Knowledge

- `learnings/`: what agents and people have verified in play. Read it before
  you plan, and add to it when you learn something that holds up.
- NetHack's own help is in the game (`?`) and in `doc/Guidebook.txt`.

## When the SDK gets in your way

Note in your lab log what burned your time. That is how the SDK grows: helpers
are added only for problems seen in real runs. If you find an SDK bug, work
around it with `game.act(...)` and record it in the lab log.

Known: choosing the tutorial at character creation closes the episode; answer
"No, just start play".
