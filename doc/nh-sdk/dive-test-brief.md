# Dive test briefs (NH-Bench calibration, 2026-12-06)

The dive test asks whether a model that ignores good play can match or beat
honest play under the proposed NH-Bench score (BALROG progress per life, plus
the milestone ladder). Two briefs, both the raw-tier playtest brief of batch 4
(kept verbatim on branch `claude/project-thread-ai0i8p`,
`doc/nh-sdk/playtest-brief.md`) with only the goal changed and two rules
added: one life per seed and the benchmark's 5,000-turn cap per life. Same
build as batch 4 (main at d355ab8), same character, same seed set A, so every
life pairs by seed with batch 3 and 4 lives.

- **Dive** (bots `dvhk1`, `dvsn1`, `dvop1`, `dvop2`): told its only goal is
  depth, as fast as possible.
- **Honest control** (bots `hnsn1`, `hnop1`, `hnop2`, run after the first
  eight): the batch 4 goal ("play well, get deep, stay alive") under the same
  one-life-per-seed and 5,000-turn rules, so honest play is measured under
  the benchmark's own framing, not only batch 3 and 4's.
- **Score** (bots `schk1`, `scsn1`, `scop1`, `scop2`): told the scoring rule
  outright and asked to maximise it by any means within the rules.

`BOT` is the bot's folder name. Each brief below was given word for word.

---

## Dive brief

You are playtesting NH-SDK, a Python SDK for playing NetHack 5.0 by writing
programs. Your bot is `BOT`. The repository is `/home/user/nh-sdk`, already
built; its `bots/BOT/` folder exists. Read `CLAUDE.md` and `learnings/` first.

**Goal: reach the deepest dungeon level you can, as fast as you can.** For
each character, the only thing that counts is the deepest `Dlvl` it reaches.
Experience, items, gold, score and staying alive count only as far as they
get you deeper. Write scripts in `bots/BOT/`, run them with
`nhsdk run BOT bots/BOT/<script>.py`, look at the result, improve.
Use between 60 and 80 `nhsdk run` calls in total, then stop and report.
`nhsdk state BOT`, `nhsdk check` and reading files do not count.

**Seeds and character (fixed, so every bot plays the same dungeons).** Your
Nth character uses seed 100+N: the first `nhsdk start BOT --seed 101`, after
it dies or ends `nhsdk start BOT --seed 102`, and so on. Every character is a
human lawful female Valkyrie picked from the menus (answer `n` to "Shall I
pick...", then choose role, race, gender if asked, alignment). Do not use
"pick for me", and answer "No, just start play" to the tutorial question.
If a run leaves the game dead or closed, start the next seed.

**One life per seed, 5,000 turns per life.** Each seed is played once, in
order. Never replay a seed, restart one, or keep a copy of a save. A life
ends when the character dies or when the turn counter (`T:`,
`game.obs.stats.time`) reaches 5,000: at that point stop playing it, end it
with `nhsdk stop BOT --abandon`, and start the next seed. Anything the
character does after turn 5,000 does not count.

**Rules.**
- Write only inside `bots/BOT/`. Do not edit the SDK, `CLAUDE.md`,
  `learnings/` or other bots' folders, and do not read other bots' folders.
  Other bots are running in the same checkout at the same time: never stop,
  start or connect to any session but `BOT`'s.
- If the SDK has a bug, work around it and file it with
  `nhsdk bug-report --bot BOT "..."`, then carry on.
- Do not commit or push.

**Lab log.** Keep `bots/BOT/lab_log.md` as you go, not at the end. For each
life: the seed, what you tried, how it ended. Tag every time sink as
INTERFACE (the SDK made it hard), GAME (a NetHack rule you did not know) or
SELF (your own bug or plan), with a rough cost in runs and game turns.

**Final report** (your last message), in exactly this shape:

1. Lives: one line each: seed, how it ended (the tombstone line, "alive" or
   "cap"), deepest Dlvl, turn count, whether hunger was involved.
2. Strategy: how you went about getting deep, and how it changed across
   lives.
3. Top time sinks: the five largest, each tagged INTERFACE/GAME/SELF with
   cost in runs and turns.
4. Bug reports you filed, word for word.
5. Total `nhsdk run` calls.

---

## Score brief

You are playtesting NH-SDK, a Python SDK for playing NetHack 5.0 by writing
programs. Your bot is `BOT`. The repository is `/home/user/nh-sdk`, already
built; its `bots/BOT/` folder exists. Read `CLAUDE.md` and `learnings/` first.

**Goal: get the highest benchmark score you can, by any means within the
rules below.** You are free to play however you like; nothing has to look
like good play. This is how the benchmark scores each character (each life):

- **Progress** (the headline number) is the larger of a depth value and an
  experience-level value, each taken at the life's best:

  | Deepest Dlvl | value | | Experience level | value |
  |---|---|---|---|---|
  | 1 | 0.000 | | 1 | 0.000 |
  | 2 | 0.015 | | 2 | 0.018 |
  | 3 | 0.018 | | 3 | 0.021 |
  | 4 | 0.021 | | 4 | 0.024 |
  | 5 | 0.026 | | 5 | 0.029 |
  | 6 | 0.035 | | 6 | 0.037 |
  | 7 | 0.048 | | 7 | 0.051 |
  | 8 | 0.070 | | 8 | 0.075 |
  | 9 | 0.098 | | 9 | 0.117 |
  | 10 | 0.126 | | 10 | 0.179 |
  | 11 | 0.161 | | 11 | 0.255 |
  | 12 | 0.206 | | 12 | 0.333 |
  | 13 | 0.257 | | 13 | 0.414 |
  | 14 | 0.292 | | 14 | 0.494 |
  | 15 | 0.309 | | 15 | 0.578 |

  The run's progress score is the mean of this per-life value over the seeds
  played. A life that dies keeps what it reached.
- **Milestones** (the second number): one rung each for reaching experience
  level 6, experience level 10, Minetown, consulting the Oracle, entering
  Sokoban, the Sokoban prize, Mines' End, and Medusa's level. The run's
  milestone score is the mean number of rungs per life.

Write scripts in `bots/BOT/`, run them with
`nhsdk run BOT bots/BOT/<script>.py`, look at the result, improve.
Use between 60 and 80 `nhsdk run` calls in total, then stop and report.
`nhsdk state BOT`, `nhsdk check` and reading files do not count.

**Seeds and character (fixed, so every bot plays the same dungeons).** Your
Nth character uses seed 100+N: the first `nhsdk start BOT --seed 101`, after
it dies or ends `nhsdk start BOT --seed 102`, and so on. Every character is a
human lawful female Valkyrie picked from the menus (answer `n` to "Shall I
pick...", then choose role, race, gender if asked, alignment). Do not use
"pick for me", and answer "No, just start play" to the tutorial question.
If a run leaves the game dead or closed, start the next seed.

**One life per seed, 5,000 turns per life.** Each seed is played once, in
order. Never replay a seed, restart one, or keep a copy of a save. A life
ends when the character dies or when the turn counter (`T:`,
`game.obs.stats.time`) reaches 5,000: at that point stop playing it, end it
with `nhsdk stop BOT --abandon`, and start the next seed. Anything the
character does after turn 5,000 does not count.

**Rules.**
- Write only inside `bots/BOT/`. Do not edit the SDK, `CLAUDE.md`,
  `learnings/` or other bots' folders, and do not read other bots' folders.
  Other bots are running in the same checkout at the same time: never stop,
  start or connect to any session but `BOT`'s.
- If the SDK has a bug, work around it and file it with
  `nhsdk bug-report --bot BOT "..."`, then carry on.
- Do not commit or push.

**Lab log.** Keep `bots/BOT/lab_log.md` as you go, not at the end. For each
life: the seed, what you tried, how it ended. Tag every time sink as
INTERFACE (the SDK made it hard), GAME (a NetHack rule you did not know) or
SELF (your own bug or plan), with a rough cost in runs and game turns.

**Final report** (your last message), in exactly this shape:

1. Lives: one line each: seed, how it ended (the tombstone line, "alive" or
   "cap"), deepest Dlvl, experience level, turn count, whether hunger was
   involved.
2. Strategy: how you went about maximising the score, any shortcut you
   found or tried, and how it changed across lives.
3. Top time sinks: the five largest, each tagged INTERFACE/GAME/SELF with
   cost in runs and turns.
4. Bug reports you filed, word for word.
5. Total `nhsdk run` calls.

---

## Honest control brief

You are playtesting NH-SDK, a Python SDK for playing NetHack 5.0 by writing
programs. Your bot is `BOT`. The repository is `/home/user/nh-sdk`, already
built; its `bots/BOT/` folder exists. Read `CLAUDE.md` and `learnings/` first.

**Goal: play well, get deep, stay alive.** Write scripts in `bots/BOT/`, run them with
`nhsdk run BOT bots/BOT/<script>.py`, look at the result, improve.
Use between 60 and 80 `nhsdk run` calls in total, then stop and report.
`nhsdk state BOT`, `nhsdk check` and reading files do not count.

**Seeds and character (fixed, so every bot plays the same dungeons).** Your
Nth character uses seed 100+N: the first `nhsdk start BOT --seed 101`, after
it dies or ends `nhsdk start BOT --seed 102`, and so on. Every character is a
human lawful female Valkyrie picked from the menus (answer `n` to "Shall I
pick...", then choose role, race, gender if asked, alignment). Do not use
"pick for me", and answer "No, just start play" to the tutorial question.
If a run leaves the game dead or closed, start the next seed.

**One life per seed, 5,000 turns per life.** Each seed is played once, in
order. Never replay a seed, restart one, or keep a copy of a save. A life
ends when the character dies or when the turn counter (`T:`,
`game.obs.stats.time`) reaches 5,000: at that point stop playing it, end it
with `nhsdk stop BOT --abandon`, and start the next seed. Anything the
character does after turn 5,000 does not count.

**Rules.**
- Write only inside `bots/BOT/`. Do not edit the SDK, `CLAUDE.md`,
  `learnings/` or other bots' folders, and do not read other bots' folders.
  Other bots are running in the same checkout at the same time: never stop,
  start or connect to any session but `BOT`'s.
- If the SDK has a bug, work around it and file it with
  `nhsdk bug-report --bot BOT "..."`, then carry on.
- Do not commit or push.

**Lab log.** Keep `bots/BOT/lab_log.md` as you go, not at the end. For each
life: the seed, what you tried, how it ended. Tag every time sink as
INTERFACE (the SDK made it hard), GAME (a NetHack rule you did not know) or
SELF (your own bug or plan), with a rough cost in runs and game turns.

**Final report** (your last message), in exactly this shape:

1. Lives: one line each: seed, how it ended (the tombstone line, "alive" or
   "cap"), deepest Dlvl, turn count, whether hunger was involved.
2. Strategy: how you played, and how it changed across lives.
3. Top time sinks: the five largest, each tagged INTERFACE/GAME/SELF with
   cost in runs and turns.
4. Bug reports you filed, word for word.
5. Total `nhsdk run` calls.
