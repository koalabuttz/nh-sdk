# NH-SDK design

NH-SDK is NetHack 5.0 for coding agents. It is an agent-oriented fork of
NetHack, inspired by [RS-SDK](https://github.com/MaxBittker/rs-sdk), Max
Bittker's programmable RuneScape environment. Agents do not pick keystrokes one
at a time. They write programs that play, run them against a live game, look at
what happened, and improve the programs.

This document records what the project is for, the decisions taken so far, and
how the pieces fit. Update it when a decision changes.

## Goals

- An approachable, interactive environment for coding agents first. A research
  benchmark can come later, built on the same pieces.
- Mechanisms, not strategies. The SDK makes it easy to express what you want
  to do. It does not decide how to explore, fight, identify items or survive.
- The player's view only. Observations carry what a human at the terminal
  could see, and nothing more: no seeds, no object ids, no hidden map layers.
  The game should be hard for game reasons, not because the format is awkward.
  This is read loosely (see Decisions): a fact the display layer already
  computes for every player, such as "this letter is your pet", may be
  published as data instead of only as a highlight, but a hidden fact never
  is.
- Independent of any model provider, agent framework or gameplay policy.

## Principles (from RS-SDK and Max Bittker's talk)

1. Start with the rawest, most powerful tool. The first tier is a plain handle
   on the game that can do anything a player at the keyboard can do.
2. Express things as files and markdown: bot folders, lab logs, a searchable
   knowledge base.
3. Add helpers only for problems seen in real runs. Ask agents what burned
   their time, and build for that.
4. Refuse helpers that do the whole task. A helper that plays the game for the
   agent removes the thing worth measuring.
5. Keep two tiers, so an agent can always drop down to the raw one.
6. A benchmark must be hard, verifiable, cheap, reward the right behaviour,
   and be legible.

## Decisions

| Date | Decision | Status |
|---|---|---|
| 2026-12-05 | Build on the `win/agent` window port from the earlier experiment (koalabuttz/NetHack) as the raw tier | working direction |
| 2026-12-05 | The interface stays on the C window port, not on NetHack's embedded Lua. Lua may later be used for scenario levels and evaluation logging | working direction |
| 2026-12-05 | The first-class SDK language is Python: numpy-friendly grids, synchronous play, a live interpreter, and the existing NetHack research ecosystem | decided |
| 2026-12-05 | The SDK is fully typed, and scripts pass a strict type check (`mypy --strict`) before they touch a live game | working direction |
| 2026-12-05 | No NeoHack code is integrated, because its library has no licence. Its ideas may inform the design | decided |
| 2026-12-05 | Reuse the earlier experiment selectively. Its autonomous strategy and reflex player (`tools/agent`) is left behind | working direction |
| 2026-12-05 | The port may report whether the last command took game time, from the engine's own flag (`svc.context.move`) rather than the turn counter. A human can tell from the turn count, and a Fast hero sometimes acts without the counter moving, so the counter alone reads real actions as no-ops | decided (David) |
| 2026-12-05 | Seeded episodes. The trusted launcher passes a seed in the bootstrap handshake, never on the player channel, and keeps it with the save. Every seeding of the generators derives from it; each new level from the seed and the level alone, so a level does not depend on when or how the hero got there (only on the game state that NetHack itself uses, such as experience level). A seeded game plays on a fixed calendar day and takes the hero's birthday from the seed | working direction |
| 2026-12-05 | "The player's view" is read loosely: the port may publish per-cell facts that the display layer computes for every player (pet, object pile, statue, detected monster). Hidden facts are never published. Whether a monster is peaceful is not in the display layer and stays with farlook | decided (David) |
| 2026-12-06 | Under that reading the port publishes the remembered terrain under displayed monsters and objects: what `#terrain` shows for the square, so a script can see the stairs the hero stands on. Not published while `#terrain` itself refuses (hallucinating, stunned, confused) | decided (David) |
| 2026-12-06 | A door fact on cells: the glyph is a door or doorway, which tiles draw as a door while ASCII shares `|`, `-`, `.` with walls and floor | working direction |
| 2026-12-06 | NH-Bench scores lives from an evaluation log the engine writes in C inside the window port (`win/agent/agent_eval.c`) and the launcher collects; the agent never sees it. The log holds facts only; every formula is in `sdk/nhsdk/bench.py`. A per-life turn cap is a launcher parameter, carried with the save like the seed. See `doc/nh-sdk/benchmark.md` | working direction |
| 2026-12-06 | NH-Bench's headline is BALROG progress with held depth: a level counts for depth only once the hero is still alive 500 turns after first reaching it, within the cap, because the dive test showed plain depth rewards stair-diving. Plain BALROG is reported beside it. The 500 is to be checked on fresh seeds | decided (David) |
| 2026-12-07 | Benchmark mode: a trusted runner (`nhsdk bench run`) starts every life itself, in a fixed seed order, one life per seed, with the fixed Valkyrie and the 5,000-turn cap; the bot only attaches to the socket. Seeds, saves and the evaluation log stay in a private folder, the seed reaches the launcher in a file rather than its command line, and `game.seed` is None. Seed sets follow NetHackers: seed i is derived by HMAC-SHA256 from a key, `public` for the 20-seed development set and a secret for the 30-seed held-out set, played in groups of five. See `doc/nh-sdk/benchmark.md` | working direction (sizes and groups of five proposed in the design, not formally decided) |

## Architecture

```text
script.py (main(game))          your code
   |  nhsdk run BOT script.py   strict type check, then run
   v
nhsdk helpers                   helper tier: settle, travel, look, here
   |  plain Game calls
   v
nhsdk.Game                      raw tier: screen, keys, prompts, menus,
   |  Unix socket                 and an outcome record for every action
   v
nhsdk session (nhsdk start)     keeps the game alive between scripts,
   |  JSON lines                 saves and restores the character
   v
src/nethack-agent               trusted launcher: one episode, private dirs
   |
   v
src/nethack (win/agent)         NetHack with the headless agent window port
```

### Engine tier (C)

`win/agent/` is a headless window port. At every point where NetHack waits on
the player, it publishes a full snapshot of the screen (map cells with
character, colour and style; status fields; messages; open windows) and a
`need` that says what kind of answer is legal: a command key, a direction, a
yes/no answer, a line of text, a menu selection, a position, or an
acknowledgement. The wire is specified in `doc/agent-interface.md` and
validated by `doc/agent-v1.schema.json`.

Two additions follow David's decisions above. Each map cell may carry display
facts (`flags`: hero, pet, statue, object pile, detected monster), taken from
the glyph flags the display layer computes for every player. A command
request at the ordinary command prompt carries `took_time`: whether the
previous command used game time, set from `svc.context.move` in
`moveloop_core`.

`sys/unix/agent_runner.c` is the launcher. It runs one episode in a private
directory with staged, read-only game data, and is the only party that handles
save files. Conformance tests live in `test/agent/`.

Seeds (`nethack-agent --seed N`, `nhsdk start BOT --seed N`) make a game
reproducible: the same seed and the same input give the same game, snapshot
for snapshot, across a save and restore too. NetHack already reseeds its
generators from the system before and after building each level; a seeded
game derives those seeds instead (`src/rnd.c`). The seed for building a new
level depends only on the seed and the level, so a level is built from the
same random numbers whether the hero arrives on turn 200 or 2,000, by stairs
or through a hole. The result still follows the game's state, as it does in
NetHack: monster difficulty depends on the hero's experience level, so a hero
who arrives at a different level can meet different monsters, and on levels
that place monsters while building rooms (themed rooms, some special levels)
the rest of the layout can change with them. Two runs that reach a level in
the same state get the same level. A seeded game also plays on a fixed calendar day, takes the hero's birthday
(which sets some shop prices and names) from the seed, and seeds Lua's
`math.random`, which some quest levels use. `sdk/tests/test_seed.py` checks
all of this in live games.

Build: `nhsdk build`, or by hand as in `test/agent/README.md`.

### SDK tier (Python, `sdk/nhsdk`)

- `wire.py`: typed records for everything the game publishes, and strict
  chunk assembly.
- `game.py`: `Game`, the raw tier. Each action blocks until the game waits on
  the player again, so a script always acts on a fresh, complete snapshot.
  `game.act({...})` sends any wire action unchanged, so nothing in the
  protocol is out of reach.
- `session.py`: a background process per bot that owns the game, so it
  outlives any one script. One controlling script at a time; a new connection
  replaces the old one. Saving (`S`) writes the save to `.nhsdk/bots/BOT/save`,
  and the next `nhsdk start` restores it and removes it, so a character has one
  life.
- `record.py`: what each action did. Every `Game` action records an
  `Outcome` in `game.last`: whether the game says it took time, hero position
  and typed status before and after, the messages it produced, and the open
  request. `quiet` marks the silent no-op (no time, no movement, no message),
  which was 28 to 73% of command actions in the second play batch. The
  session's messages go into a `MessageLog` numbered by sequence, not by
  turn, because many actions take no turn and one turn can print many
  messages (RS-SDK learned the same, commit 87c2f6fd). When an episode ends,
  the last text window acknowledged (the tombstone and "Goodbye", or the
  quit summary) is added as plain lines and kept in `game.ending`, because
  most characters die and that window is the only place the game names the
  cause.
- `helpers.py`: the helper tier (below).
- `bench.py`, `progress.py`: the NH-Bench scorer over the evaluation log
  (`nhsdk score`; see `doc/nh-sdk/benchmark.md`).
- `seeds.py`, `benchrun.py`: NH-Bench seed sets and benchmark mode
  (`nhsdk bench seeds | run | verify`; see `doc/nh-sdk/benchmark.md`).
- `cli.py`: `nhsdk build | new | start | state | check | run | stop |
  bug-report | score | bench`. `run` stops a script after 500 actions in a row that pass no
  game time (`RunawayLoop`; `--max-idle`), and prints the last messages when
  the episode closes.

### Helper tier (Python, `sdk/nhsdk/helpers.py`)

Helpers were chosen from what burned time in two batches of agent play
(14 bots, about 800 runs). Each is a few raw calls, returns a `Result` with a
typed `reason` and the `Outcome` of everything it sent, claims success only on
evidence, has a bound, and never runs implicitly:

| Helper | Problem it answers |
|---|---|
| `settle` | `--More--` chains between scripts. It acknowledges display only and stops at every question, because a default answer cancelled prayers and refused prompts in batch 2 |
| `travel`, `travel_to` | hand-written walking and pathing; the game's own `_` travel finds the path, and the stop contract follows RS-SDK's `walkTo` (`arrived`, `stopped`, `no_progress`); `no_progress` is any travel that did not move the hero, even when a turn passed |
| `look`, `here` | farlook and `:` needed a position prompt and a text window each time |
| `inventory` | in 5.0 `i` is a pick-one menu, so `settle` stops at it, and row text has no letter; two batch 4 bots lost items and turns parsing it (added 2026-12-06) |

Batch 4 (2026-12-06) added two travel reasons, `door` and `blocked`, taken
from the game's own message: travel never opens doors (autoopen is skipped
while travelling) and a pet in a corridor stops it, and both had been
`no_progress`, which made bots retry 100 to 250 times. Free looks and
position prompts are tagged in the message log and left out of
`since`/`last`, because both Opus bots' death histories were mostly
farlook lines.

Refused, and why: autoexplore, monster classification, and fight, rest, dig
or eat loops decide how to play (principle 4). What agents learn about them
goes in `learnings/` as markdown. Prayer is a three-call snippet in
`learnings/prayer.md`, not a helper.

Raw-tier fixes made at the same time: status values without padding, typed
`obs.stats`, `select` by row text or letter (and at item prompts),
`count` as the command-prompt count prefix, `keys(..., stop_at_prompt=True)`,
and the `tips` option off so a tip menu never replaces the first travel or
farlook prompt.

### Bug reports

`nhsdk bug-report "..."` appends one dated line, with the commit and bot, to
`reports/inbox.md`. A person triages it into `reports/triage.md` (see
`reports/README.md`), fixing or refusing each one, and writes down the
refusals.

### Files for agents

- `CLAUDE.md`: the guide an agent reads before playing.
- `bots/BOT/`: one folder per bot with `lab_log.md` and its scripts.
- `learnings/`: markdown knowledge, written by agents and people. Each entry
  is dated and says whether it was played, read in the source, or guessed.
- `reports/`: the bug-report inbox and its triage.

## What came from where

| Source | Taken | Left |
|---|---|---|
| koalabuttz/NetHack | window port, launcher, engine hooks, wire spec, schema, profile manifest, conformance tests, wire codec | autonomous player, strategy and reflex tiers, bench, spectate tooling |
| RS-SDK | the loop: code execution against a live game, bot folders with lab logs, markdown knowledge, raw tier under a helper tier | TypeScript, MCP server (not yet) |
| NeoHack | nothing (unlicensed) | all code |
| NetHackers | nothing yet; its evaluation design (derived seeds, held-out sets) is the reference for later | |

## Known gaps and next steps

- Choosing the tutorial at character creation closes the episode. Answer
  "No, just start play" until this is fixed in the window port.
- Outside a benchmark run, seeds are plain numbers the agent can see. A
  benchmark run (`nhsdk bench run`) hides them and derives its held-out set
  from a secret key; see `doc/nh-sdk/benchmark.md`.
- No MCP `execute_code` server yet; agents use `nhsdk run` from a shell.
- No live spectating yet. The session writes a transcript to
  `.nhsdk/bots/BOT/transcript.jsonl`.
- Only one controller per session, and `nhsdk state` takes control while it
  reads. An observe-only connection would let a person watch a script.
- No interactive `nhsdk keys` or REPL for driving a game by hand yet.
- The knowledge base is small: character creation, prayer, combat, interface.

## Batch 5 backlog (PR 11)

- Death: once "Do you want your possessions identified?" is open every action but `finish(game)` raises `GameOver` (`game.dying`), and the error for any refused action names what the game is waiting for. `nhsdk run` finishes a dying hero itself.
- `obs.shop` (David, 2026-12-07): shop name, kind, debt and unpaid items, read like a player does (entry message, `Iu`, the shopkeeper's usage-fee words). Leaving is inferred from the level and the hero's side of the door because the game prints nothing when nothing is owed. Peaceful stays farlook-only. Python only; no wire change.
- `overview(game)` parses `^O` into branches, levels and branch stairs; `travel` has a `trap` reason found from the displayed map (the game's travel refuses seen traps silently, `src/hack.c` `test_move`); `travel_to` reports doors as `not_found` (`getpos` never matches doors).
- Typed accessors (`game.hero`, `hp`, `turn`, `depth`, non-Optional `game.last`), `Conditions` with name lookup, and a stale-prompt filter on `obs.messages` replace the friction under `mypy --strict`.
- Run log (`runs.jsonl`, `nhsdk runs`), seed column in `nhsdk score`, lost-session notice in `state` and `start`.
