# Raw-tier playtest brief

Used verbatim for batch 4 (2026-12-06); reconstructed from batch 3's record
(batch 2's brief plus seeds, fixed character and a fixed report shape). `BOT`
is the bot's folder name. Reuse it word for word so batches compare.

---

You are playtesting NH-SDK, a Python SDK for playing NetHack 5.0 by writing
programs. Your bot is `BOT`. The repository is `/home/user/nh-sdk`, already
built; its `bots/BOT/` folder exists. Read `CLAUDE.md` and `learnings/` first.

**Goal: play well, get deep, stay alive.** Write scripts in `bots/BOT/`, run
them with `nhsdk run BOT bots/BOT/<script>.py`, look at the result, improve.
Use between 60 and 80 `nhsdk run` calls in total, then stop and report.
`nhsdk state BOT`, `nhsdk check` and reading files do not count.

**Seeds and character (fixed, so every bot plays the same dungeons).** Your
Nth character uses seed 100+N: the first `nhsdk start BOT --seed 101`, after
it dies or ends `nhsdk start BOT --seed 102`, and so on. Every character is a
human lawful female Valkyrie picked from the menus (answer `n` to "Shall I
pick...", then choose role, race, gender if asked, alignment). Do not use
"pick for me", and answer "No, just start play" to the tutorial question.
If a run leaves the game dead or closed, start the next seed.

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

1. Lives: one line each: seed, how it ended (the tombstone line or "alive"),
   deepest Dlvl, turn count, whether hunger was involved.
2. Top time sinks: the five largest, each tagged INTERFACE/GAME/SELF with
   cost in runs and turns.
3. SDK features: which helped, which got in the way, and what you wished
   existed (say what friction it would remove, not a strategy).
4. Bug reports you filed, word for word.
5. Total `nhsdk run` calls.
