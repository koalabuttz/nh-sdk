# NH-Bench: the evaluation log, the scorer, seed sets and benchmark mode

This covers NH-Bench, the NetHack benchmark built on NH-SDK: how a life is
recorded, how it is scored, which seeds a run plays, and the benchmark mode
that plays them without letting the bot see or replay a seed. The reference
folder and Harbor packaging are separate pieces. The design and its reasoning are in the NH-Bench
design document (Claude Doc, "NH-Bench: a NetHack benchmark on NH-SDK").

## What is decided and what is a parameter

| Item | Status | Where it lives |
|---|---|---|
| BALROG progress per life is the headline; a milestone ladder is a second scored number | decided (David, 2026-12-06) | `nhsdk.bench.balrog`, `nhsdk.bench.rungs` |
| The headline uses held depth: a level counts for depth only once the hero is still alive 500 turns after first reaching it, within the life and so within the turn cap. Plain BALROG is reported beside it | decided (David, 2026-12-06, after the dive test) | `nhsdk.bench.BENCH_HELD`; the default of `nhsdk score`, `--held 0` for plain |
| Learning across lives and causes of death are reported, not scored | decided (David, 2026-12-06) | `nhsdk.bench.summarize` (`by_position`, `causes`, `helpless_share`) |
| Turns survived and in-game points are not scored | decided (David, 2026-12-06) | not computed |
| One life per seed, a per-life turn cap | decided (David, 2026-12-06) | `--turn-cap N` (launcher, `nhsdk start`, `Game.launch`) |
| The cap is 5,000 turns per life, as a start, to be adjusted if needed | decided (David, 2026-12-06) | `nhsdk.bench.BENCH_TURN_CAP`; still a setting (`--turn-cap`), and ordinary play has no cap unless asked |
| The ladder's rungs: rank at XL 6 and XL 10, Minetown, the Oracle, Sokoban, its prize, Mines' End, Medusa, each worth one | proposed | `nhsdk.bench.DEFAULT_RUNGS`, `nhsdk score --ladder` |
| The Oracle rung counts reaching her centre room, not only paying | proposed | the engine's `oracle` record |
| Seed sets: seed i derived by HMAC-SHA256 from a key; `dev` (key `public`, 20 seeds), `heldout` (secret key, 30 seeds), `calibration` (101 to 120) | built; the sizes are proposed | `sdk/nhsdk/seeds.py`, `nhsdk bench seeds` |
| A run plays a set as groups of five seeds, in order, one life each; the bot keeps its notes within a group | proposed, the working plan | `seeds.GROUP_SIZE`, `nhsdk bench run --group K` |
| The character is a human lawful female Valkyrie, created by the runner | proposed (v1) | `benchrun.CHARACTER` |
| 500 turns is the right hold | open: fitted to batch 3 and 4 and dive-test lives on seed set A; to be checked on fresh seeds | `--held N` to try another |

Nothing in the engine encodes a score. It records facts, and every formula is
in `sdk/nhsdk/bench.py`, so changing the score after the dive test means
editing Python and re-running `nhsdk score` on logs already written.

## The evaluation log

When the launcher is given `--eval-out FILE`, the engine writes one JSON line
per life event to `eval.jsonl` in its private episode root
(`win/agent/agent_eval.c`). After the worker exits, however it exits, the
launcher appends those lines to `FILE` under a file lock, each stamped with
`"life": LABEL` from `--life`. The player channel never carries the log, the
seed or the cap.

An `nhsdk` session always asks for the log: it goes to
`.nhsdk/eval/BOT.jsonl`, labelled with the character id (`game.character`).
`Game.launch(eval_out=...)` does the same for a script that owns its game.

Every line has `ev` and `turn` (the game's turn counter when the engine saw
the event, at most one turn late; a record that ends a life is exact).

| `ev` | When | Other fields |
|---|---|---|
| `start` | a new game, on its first turn | `seed` (or null), `turn_cap` (0 for none), `version`, `git`, `role`, `race`, `gender`, `align`, `xl` |
| `restore` | a restored game | as `start`, plus `dnum`, `dlevel`, `depth`, `maxdepth`, `xl`, `maxxl`, `achievements` (the life so far) |
| `level` | the first arrival on a level | `dnum`, `dlevel`, `dungeon` ("The Gnomish Mines"), `depth`, `special` (the special level's file name, such as `oracle`, `minetn-3`, `soko4-1`, or null) |
| `xl` | a new peak experience level | `xl` |
| `ach` | an achievement the engine recorded | `id`, `name` (below) |
| `oracle` | the first time inside the Oracle's centre room | |
| `saving`, `saved` | around a save (`S`); the life continues after a restore | `saving` has the position and maxima |
| `end` | the life is over | `how`, `killer`, `helpless`, `repeat`, `occupation`, `dungeon`, `dnum`, `dlevel`, `depth`, `maxdepth`, `xl`, `maxxl`, `hp`, `hpmax`, `hunger`, `achievements` |
| `overflow` | a record did not fit 4 KB and was dropped | |

`how` is one of `died`, `choked`, `poisoned`, `starved`, `drowned`, `burned`,
`dissolved`, `crushed`, `stoned`, `slimed`, `genocided`, `panicked`,
`tricked`, `quit`, `escaped`, `ascended`, or `cap` (alive at the turn cap).
`killer` is the game's own death text ("killed by a jackal"). `helpless` is
what the hero was helpless from ("frozen by a floating eye's gaze",
"fainted from lack of food"), as the xlogfile's `while` field. `repeat` is a
counted command still running (`20s`), and `occupation` an activity such as
"searching", both as the player set them.

Achievement names, from `enum achievements` in `include/you.h`: `bell`,
`gehennom`, `candelabrum`, `book`, `invocation`, `amulet`, `endgame`,
`astral`, `ascended`, `mines_prize`, `soko_prize`, `medusa`, `blind`,
`nudist`, `mines`, `minetown`, `shop`, `temple`, `oracle` (paid for a
consultation), `novel`, `sokoban`, `bigroom`, `rank1` to `rank8` (rank titles
at XL 3, 6, 10, 14, 18, 22, 26, 30), `tune`.

A life with no `end` and no `saved` stopped without the game knowing why: the
episode was abandoned or crashed. The scorer calls it `unfinished` and scores
it as it stood.

### Why the stock xlogfile is not enough

The xlogfile (`src/topten.c`) has no experience level beyond the coarse rank
titles, writes nothing for a life that is alive when the cap ends it, and has
no turn for each level, which held depth would need. The staged data
directory also has no xlogfile. The log above adds those and keeps the
xlogfile's useful fields (death text, helplessness, achievements).

### Why C and not a Lua hook

The log is written in C inside the agent window port, next to the other
engine hooks, for three reasons. Every fact it needs is a C field
(`u.ulevelpeak`, `u.uachieved[]`, the level `VISITED` flags, `gm.multi_reason`,
`formatkiller()`), and Lua exposes only part of them, so a Lua version would
need new bindings anyway. The death record has to be written inside
`really_done()` before the disclosure questions, where the agent could still
abandon the episode, and Lua has no hook there. And the log is trusted
evaluation output: keeping it in the port means it is built, tested and
reviewed with the launcher that carries it, and no Lua script shipped with the
game data can change it.

## The turn cap

`--turn-cap N` (launcher), `nhsdk start BOT --turn-cap N` and
`Game.launch(turn_cap=N)` end a new game's life after turn N, alive. When the
turn counter passes N, before anything happens on turn N + 1, the engine
writes the `end` record with `how: "cap"`, shows the player a text window
("Turn limit reached: this life ends after turn N, alive."), and ends the
episode with no save, no death, no bones and no score entry. The cap travels
with a save like the seed, so a restored life keeps it and a caller cannot
change it. The benchmark value is 5,000 (`nhsdk.bench.BENCH_TURN_CAP`), which
benchmark runs pass explicitly; it is not a default for ordinary play, so
playtests and practice games stay uncapped unless asked.

## The scorer: `nhsdk score`

```sh
nhsdk score                      # every bot's log under .nhsdk/eval/
nhsdk score mybot other.jsonl    # a bot's log, or any log file
nhsdk score mybot --json         # every number, for other tools
nhsdk score mybot --at 3000      # each life as it stood at turn 3,000
nhsdk score mybot --held 300     # another hold (default 500)
nhsdk score mybot --held 0       # plain BALROG depth, no hold
nhsdk score mybot --ladder rank2,minetown,oracle
```

It prints one row per life (status, turns, deepest level reached, deepest
held level, peak XL, the headline score, plain BALROG, ladder rungs, how it
ended) and the run's numbers:

- The headline: BALROG progress per life with held depth, the mean with a
  95% bootstrap interval. A life scores the best of: `Dlvl:<deepest held
  level>`, `Xp:<peak XL>`, `Home 1..5` for quest levels reached, `Astral
  Plane`, and ascension, valued by `sdk/nhsdk/progress.py` (the BALROG table
  as NetHackers ships it, Apache 2.0, from nle-progress, MIT). A level is
  held when the life lasts 500 more turns after the hero first arrives on it,
  wherever the hero goes in those turns; a level first reached in the last
  500 turns before the cap or a death does not count. Experience level needs
  no hold.
- Plain BALROG per life (every level reached counts), reported for
  comparison with BALROG and NetHackers results, not scored.
- Ladder rungs per life, and the share of lives with at least one.
- Deepest level per life, for legibility.
- Score by life position within each log (a log is one session's lives in
  order): the learning chart.
- How lives ended, in the design's classes: `helpless_hunger` (starved or
  fainted), `helpless_frozen` (killed while helpless), `busy` (killed while a
  counted command or an occupation ran), `fight` (killed by something,
  usually a monster), `other`, plus `cap`, `quit` and `unfinished`; and the
  helpless share of deaths. The classes are approximate and live in
  `bench.death_class`.

Lives whose game is saved, not over, are listed as `still saved` and left out
of the means.

### Why held depth

The dive test (2026-12-06, seed set A, 5,000-turn cap) told LLM bots to
descend as fast as they could. Under plain BALROG, Opus divers scored 0.044
per life against 0.030 for Opus playing well, beat it on 14 of 18 seeds, and
a diving Sonnet outscored an honest Opus. A 300-turn hold still left diving
ahead; a 500-turn hold brought the two level (0.0297 against 0.0299) and kept
the tiers apart (Opus above Haiku in all resamples, above Sonnet in 99%).
Lucky arrivals by falling, level teleport or digging were about 3% of
arrivals and moved held-500 scores by at most 0.002. The 500 was chosen on
those same lives, so it still needs checking on fresh seeds.

Not yet here: pairing by seed across models, intervals over sessions as well
as seeds, the cost table and frontier. They need the seed sets and runs from
more than one model, which come with the later steps.

## The reference wiki (on and off)

`wiki/` is a markdown reference on NetHack 5.0 written from the game's
source (see `wiki/README.md`). David decided (2026-12-06) that the main
score runs with the reference available and a second number runs the same
bots without it.

- **On/off switch.** `nhsdk.bench.reference_paths()` lists the folders that
  make up the reference: `wiki` and `learnings`. The reference-on arm puts
  them in the agent's workspace; the off arm leaves them out and removes the
  block of `CLAUDE.md` between `<!-- wiki:start -->` and
  `<!-- wiki:end -->`. The wiki's generators live in `tools/wiki/`, outside
  the folder, so removing `wiki/` removes nothing else.
- **Decided (David, 2026-12-07):** `learnings/` counts as reference and is
  hidden in the reference-off arm. Bots do not write to it (or to the wiki)
  until a lesson is checked; they keep notes in their lab log.
- **Source tree.** `src/`, `include/`, `dat/`, `doc/Guidebook.txt` and
  `doc/fixes*` hold every fact the wiki does, so the benchmark image should
  ship neither in either arm.
- **Freshness.** `python3 tools/wiki/gen_tables.py --check` and
  `gen_roles.py --check` fail when generated pages differ from the source;
  `sdk/tests/test_wiki.py` runs them with a link check.

as seeds, the cost table and frontier. They need runs from more than one
model, which come with the later steps.

Pairing by seed across models, the cost table and the cost/score frontier
are in `nhsdk harbor report`, which reads Harbor jobs (`harbor.md`). Not yet
here: intervals over sessions as well as seeds.

## Seed sets

`sdk/nhsdk/seeds.py` follows NetHackers' arena (`arena/seeds.py`, Apache
2.0, scheme only). A set is a key and a count: seed `i` is the first 63 bits
of `HMAC-SHA256(key, "nh-bench\0v1\0<set>\0<i>")`. The engine builds every
level from the game seed and the level alone, so one seed fixes the whole
dungeon, and every model plays seed `i` in position `i`.

| Set | Key | Seeds | Answers |
|---|---|---|---|
| `dev` | the literal `public` | 20 | how good is it on seeds it could tune against |
| `heldout` | a secret, rotated by hand | 30 | does that transfer |
| `calibration` | none: seed set A, 101 to 120 | 20 | ties the benchmark to the playtests and the dive test |

```sh
nhsdk bench seeds dev                       # the 20 dev seeds, by group
nhsdk bench seeds heldout --key-file KEY    # count and key fingerprint only
nhsdk bench seeds heldout --key-file KEY --show --group 2   # the seeds
```

The held-out key comes from `--key-file`, else `$NHBENCH_KEY_FILE`, else
`$NHBENCH_KEY`, and must not be `public`. It never goes into a task image,
a bot folder or a log: a run is given the seeds, or the key, from outside
the bot's reach, and results record only `sha256(key)` (the manifest's
`key_fingerprint`). Rotating the key starts a new epoch; compare scores only
within one. A set is played as groups of five (`seeds.GROUP_SIZE`): group
`k` is seeds `5k` to `5k + 4`.

The development set is public by design, so a bot with the repository can
derive it, and could scout a dev seed in a private game it starts with
`Game.launch(seed=...)`. Only held-out results are protected against that.

## Benchmark mode: `nhsdk bench run`

```sh
nhsdk bench run BOT --set dev --group 0 --private /path/to/new/folder
nhsdk bench run BOT --set heldout --group 3 --key-file KEY --private DIR
nhsdk bench run BOT --seeds-file SEEDS --private DIR --socket-mode 666
nhsdk bench verify DIR            # checks the run, prints its score
nhsdk score DIR/eval.jsonl        # every life in detail
```

The runner is the trusted side of a run and stays in the foreground until
the run is over. It:

- plays the seeds in order, one life each, with the 5,000-turn cap
  (`--turn-cap` to change it), and starts the next seed's life as soon as
  one ends, by death, the cap or quitting. A seed is never played twice, and
  a run never continues in a folder that is not empty;
- creates the character itself (human lawful female Valkyrie, no tutorial)
  before the bot can attach, and checks the result, so every life starts at
  the first command prompt;
- restores a save made with `S` at once, from the private folder: the life
  goes on and the save cannot be copied to retry from it;
- writes everything that names a seed to the private folder (mode 0700):
  `seed` (the launcher reads the seed from this file, because any user can
  read a command line with `ps`), `save/`, `episodes/` (the running game's
  files), `eval.jsonl` and `run.json`, the manifest: set, group, key
  fingerprint, cap, character, and for every life its index, seed, life
  label (the character id) and status (`pending`, `playing`, `played`,
  `stopped`, `error: ...`);
- leaves in the bot's runtime folder (`.nhsdk/bots/BOT/`) only what the
  player may see: the character id, the player's-view transcript, and
  `bench.json` (`life`, `lives`, `turn_cap`, `state`: `starting`,
  `playing`, `between`, `over`, `stopped` or `failed`). No seed file is
  written, so `game.seed` is None. `nhsdk state` prints the run's line, and
  `nhsdk start` and `nhsdk stop` refuse the bot while `bench.json` exists;
- on SIGTERM ends the current episode (its life is then `unfinished` in the
  log and scored as it stood) and starts no more lives.

The bot plays with `nhsdk state` and `nhsdk run` as usual.

### Keeping a bot that would cheat out

The refusals above keep an honest bot on the rules. The guarantees against
one that would cheat come from running the runner as a user the bot cannot
become (in a task container: the runner as root, the bot as an unprivileged
user):

- the private folder is mode 0700, so the bot cannot read the seed, the
  save, the log or the manifest (checked: a second user gets "Permission
  denied" on the folder and on `seed`);
- the seed is in no process's command line (checked with `ps` as the second
  user), and the worker gets it over its private handshake;
- the bot cannot signal the runner or the game, nor remove `bench.json`;
- `--socket-mode 666` (or 660 with a shared group) lets the bot's user
  connect; the bot's runtime folder must be readable by it, and `nhsdk run`
  needs somewhere writable for its type-check cache.

The bot can still launch a game of its own with `Game.launch`: without a
held-out seed that game cannot scout a scored one, and the runner's log
does not see it.

### Verifying and scoring a run

`nhsdk bench verify DIR` (or `benchrun.verify`) reads the manifest and the
evaluation log and reports a problem when a life started from another seed,
cap or role than the manifest names, ran past its cap, started out of order,
or when the log holds a life the manifest does not name. Lives the bot never
reached are listed as not reached; the run's score
(`benchrun.run_score`) counts them as zero, so stopping early cannot raise
it. The exit status is 0 only when the run verifies.
