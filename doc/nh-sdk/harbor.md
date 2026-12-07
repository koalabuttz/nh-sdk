# NH-Bench on Harbor: packaging, running, cost

NH-Bench runs on [Harbor](https://harborframework.com), the framework
Terminal-Bench and RuneBench use: a benchmark is a folder of tasks, a job
runs an agent with a model on every task, and each trial leaves a
`result.json` with the verifier's rewards and the agent's tokens and cost.
This page says how NH-Bench maps onto it. Checked against Harbor 0.28.0
(December 2026); the scoring itself is in `benchmark.md`, bench mode and the
seed sets in `sdk/nhsdk/benchrun.py` and `sdk/nhsdk/seeds.py`.

## One command

```sh
pip install harbor                      # the Harbor CLI, on the host
nhsdk harbor run --set dev -m anthropic/claude-opus-5-5
```

That builds the base image from `HEAD`, writes the tasks for the set (both
arms), runs `harbor run` on them with Claude Code, and prints the report,
also saved as `jobs/<job>/nh-bench-report.md` and `.json`. Useful options:

| Option | Default | Meaning |
|---|---|---|
| `--set dev\|heldout\|calibration` or `--seeds-file F` | | the seeds; `heldout` needs its key (`--key-file`, `$NHBENCH_KEY_FILE` or `$NHBENCH_KEY`) |
| `--groups 0,2` | all | which groups of five |
| `--arms ref,blind` | both | `ref`: reference folder on (the main score); `blind`: off (the second number) |
| `-a AGENT`, `-m MODEL` (repeatable) | `claude-code` | any Harbor agent and model |
| `-k N` | 1 | attempts per task |
| `-n N` | 4 | trials at once |
| `--agent-timeout S` | 10800 | wall-clock seconds for one group of five lives |
| `--network open\|allowlist` | `open` | see Network below |
| `--image TAG`, `--no-image` | `nh-bench:latest` | the base image; `--no-image` uses it as it is (push it to a registry for cloud environments) |
| `--prices F` | | price table for agents that report tokens but not cost |
| `-- ARGS` | | passed to `harbor run` as they are, e.g. `-- -e modal` |

The pieces can be run on their own: `nhsdk harbor image`, `nhsdk harbor tasks
--set dev --out DIR` (then `harbor run -p DIR ...` by hand), and `nhsdk harbor
report JOB_DIR ...`.

## A task

One task is one *group*: five seeds played in order, one life each, with the
5,000-turn cap, as the design proposes. The bot's notes stay in its folder
for the five lives and go no further. Each group comes in two arms, so a set
of 20 seeds is 8 tasks: `dev-g0-ref` ... `dev-g3-ref`, `dev-g0-blind` ...

```
dev-g0-ref/
├── task.toml              agent runs as "player", shared verifier, healthcheck starts the game
├── instruction.md         the run's rules and score, in the agent's words
├── environment/
│   ├── Dockerfile         FROM the base image; adds the seeds and the workspace
│   ├── seeds              the group's seeds (copied root-only, mode 600)
│   └── workspace/         becomes /home/player/nh-bench, the agent's folder
│       ├── CLAUDE.md, AGENTS.md   the SDK guide (blind arm: no pointers to the reference)
│       ├── bots/player/   lab_log.md, script.py
│       ├── doc/Guidebook.txt      the game's own manual, both arms
│       └── wiki/, learnings/      the reference folder, ref arm only
└── tests/test.sh          nhsdk harbor verify
```

The task Dockerfiles start `FROM` the base image, built from
`bench/harbor/Dockerfile`. Its runtime stage holds the game binaries, the
staged game data (root-only), the SDK and its guide, and nothing of the
game's source, data files or docs, which contain everything the reference
folder does. So the blind arm has only the game's own help, and the ref
arm has its folder.

### Who can see what

The agent runs as the unprivileged user `player`; root hosts the game.

1. Before the agent starts, Harbor runs the task's healthcheck as root:
   `nhsdk harbor up` starts `nhsdk bench run player --seeds-file
   /root/nhbench/seeds --private /root/nhbench/private --socket-mode 0666`
   once and waits for the game's socket. The runner makes each life's
   character, passes the seed through a root-only file (never argv, which
   `ps` shows to every user), keeps saves, episodes and the evaluation log in
   the private folder, and starts the next seed when a life ends.
2. The agent plays through `nhsdk state player` and `nhsdk run player ...`.
   It can read its runtime folder (`$NHSDK_STATE`, the character id and
   `bench.json`: life N of 5, cap, state) but not the seeds, the private
   folder or the game data. `nhsdk start` and `stop` refuse in bench mode.
3. After the agent finishes or times out, Harbor runs `tests/test.sh` as root
   in the same container (`environment_mode = "shared"`: the log is in this
   container, and the life in play only reaches the log when its launcher
   exits). `nhsdk harbor verify` kills what the player left running, stops
   the runner with SIGTERM (the current life ends where it stands, and its
   records are written), runs `nhsdk bench verify`, scores the group and
   writes to `/logs/verifier/`:
   - `reward.json`: Harbor's reward. `reward` is the headline (BALROG with
     held depth, mean over the five seeds, a seed never reached scoring 0),
     with `balrog_plain`, `rungs`, `max_depth`, `lives_played`,
     `lives_finished`, `deaths` and `valid`. A run that fails `bench verify`
     scores 0 and `valid` 0.
   - `lives.json`: one row per seed (with the seed: the job folder is the
     operator's, not the agent's), the verify result and any stray lives.
   - `eval.jsonl`: the raw evaluation log, so a report can rescore it.
   - `verify.txt`: `nhsdk bench verify`'s output.

`harbor lint` warns that the verifier shares the agent's sandbox; that is
deliberate, for the reason in step 3.

### Network

By default the container's network is open, because the agent needs its
model API and, with Harbor's installed agents, the package hosts it installs
from. The blind arm's instruction asks the agent not to look NetHack up
online, which is a request, not a guarantee. `--network allowlist` makes the
environment an allowlist: the model APIs (`api.anthropic.com`,
`api.openai.com`, `generativelanguage.googleapis.com`, `openrouter.ai`) and
the install hosts (npm, PyPI, `claude.ai`, Debian, `astral.sh`), plus any
`--allow-host`. GitHub is left out because it hosts NetHack's source and
spoilers. Harbor's Docker environment cannot narrow the network after the
agent is installed, so the list holds for setup too, and an agent that
installs from elsewhere needs `--allow-host`. The allowlist needs Harbor's
egress sidecar and a kernel with nftables; it was not exercised here (the
sandbox this was built in has no nftables), only the open network was.

## The report

`nhsdk harbor report JOB_DIR ...` reads every NH-Bench trial under the given
folders (one job or many: compare models across jobs), rescored from
`eval.jsonl` with the current formulas (`--held N` to try another hold), and
prints, for each configuration (model, agent, arm):

- the headline per life with a 95% bootstrap interval, plain BALROG, ladder
  rungs and deepest level, and how many lives were played, never reached or
  in invalid runs;
- cost beside the score, as RuneBench reports it: dollars per life and in
  total, input and output tokens per life, and agent hours. Costs come from
  what the agent reported to Harbor (`AgentContext.cost_usd`; Claude Code and
  Codex report it). For an agent that reports tokens only, `--prices F` takes
  a JSON table `{"model": [input, output, cache read]}` in dollars per
  million tokens, and those costs are marked `*`;
- the cost/score frontier for each arm: the configurations that no other one
  matches or beats on both score and cost per life;
- comparisons paired by seed: for two configurations in the same arm, and
  for each model's ref arm against its blind arm (the reference folder's
  effect), the mean difference per life on the seeds both played, its 95%
  bootstrap interval over those seeds, and how often a resample puts the
  first one ahead. A seed played several times (`-k`) is averaged first.
  Every model plays the same dungeons, so the comparison is not luck of the
  draw.

`--json` gives every number.

## Testing the packaging without a model

`bench/harbor/scripted_agent.py` is a Harbor agent that plays with a fixed
script and spends nothing: a baseline and a smoke test.

```sh
nhsdk harbor tasks --set calibration --groups 0 --out /tmp/tasks
PYTHONPATH=bench/harbor harbor run -p /tmp/tasks \
    -a scripted_agent:ScriptedAgent -m scripted/searcher -o /tmp/jobs
nhsdk harbor report /tmp/jobs
```

The default script (`baselines/searcher.py`) searches in place until the
hero starves, so its five lives take seconds and score 0; it checks that
lives start, end, move on and are scored. On 2026-12-07 this ran both arms
of calibration group 0 in Harbor's Docker environment in 31 seconds: 10
lives played, both trials verified, report as expected.

## Not done yet

- The base image is built locally. For cloud environments (Modal, Daytona,
  ...) push it to a registry and pass `--image REGISTRY/nh-bench:TAG`.
- The 500-turn hold still needs its check on fresh seeds (`benchmark.md`).
- The time limit per group (3 hours by default) is a guess: RuneBench found
  short limits penalise models that plan first or answer slowly.
