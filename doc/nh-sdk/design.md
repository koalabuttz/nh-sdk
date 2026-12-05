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
| 2026-12-05 | "The player's view" is read loosely: the port may publish per-cell facts that the display layer computes for every player (pet, object pile, statue, detected monster). Hidden facts are never published. Whether a monster is peaceful is not in the display layer and stays with farlook | decided (David) |

## Architecture

```text
script.py (main(game))          your code
   |  nhsdk run BOT script.py   strict type check, then run
   v
nhsdk.Game                      raw tier: screen, keys, prompts, menus
   |  Unix socket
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

`sys/unix/agent_runner.c` is the launcher. It runs one episode in a private
directory with staged, read-only game data, and is the only party that handles
save files. Conformance tests live in `test/agent/`.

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
- `cli.py`: `nhsdk build | new | start | state | check | run | stop`.

There is no helper tier yet. It should grow out of real runs (principle 3).

### Files for agents

- `CLAUDE.md`: the guide an agent reads before playing.
- `bots/BOT/`: one folder per bot with `lab_log.md` and its scripts.
- `learnings/`: markdown knowledge, written by agents and people, verified in
  play.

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
- No seed control yet, so games are not reproducible. Needed before any
  benchmark.
- No MCP `execute_code` server yet; agents use `nhsdk run` from a shell.
- No live spectating yet. The session writes a transcript to
  `.nhsdk/bots/BOT/transcript.jsonl`.
- Only one controller per session, and `nhsdk state` takes control while it
  reads. An observe-only connection would let a person watch a script.
- The knowledge base is empty.
