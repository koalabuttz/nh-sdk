"""NH-Bench as Harbor tasks: build them, host the game, score a trial.

Harbor (https://harborframework.com) runs a benchmark as tasks.  A task is
a folder with an instruction, a container image and a verifier; a job runs
an agent (Claude Code, Codex, ...) with a model on every task and writes a
``result.json`` per trial with the verifier's rewards and the agent's tokens
and cost.  This module makes NH-Bench fit that:

- One task is one *group*: five seeds played in order, one life each, with
  the 5,000-turn cap, in one container, so the bot's notes carry from life
  to life within the group and no further.
- Each group comes in two *arms*: ``ref`` with the reference folder (the
  game wiki and ``learnings/``) in the workspace, which gives the main
  score, and ``blind`` without it, which gives the second number.
- Inside the container the agent runs as the unprivileged user ``player``.
  The game is hosted by root: ``nhsdk harbor up`` (the task's healthcheck,
  which Harbor runs as root before the agent starts) starts the bench-mode
  runner (``nhsdk bench run``), which reads the root-only seed file, starts
  each life itself and keeps the evaluation log in a root-only folder.  The
  agent sees the game only through ``nhsdk state`` and ``nhsdk run``.
- ``nhsdk harbor verify`` (the task's ``tests/test.sh``, run as root in the
  same container after the agent) stops the game, checks the run with
  ``nhsdk bench verify``, scores the evaluation log and writes Harbor's
  ``reward.json``, plus ``lives.json`` and the raw ``eval.jsonl`` so a
  report can rescore it later.

``nhsdk.costs`` reads Harbor job folders back into the score and cost table.
The full layout and commands are in ``doc/nh-sdk/harbor.md``.
"""

from __future__ import annotations

import argparse
import json
import re
import os
import shlex
import shutil
import signal
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

from . import bench

# ---- the container's layout --------------------------------------------------

#: The bot's name inside every task container.
BOT = "player"
#: The unprivileged account the agent runs as.
PLAYER = "player"
#: The agent's working folder: its bot folder, notes and reference.
WORKSPACE = Path("/home/player/nh-bench")
#: Root-only: the group's seeds, one per line, in play order.
SEEDS_FILE = Path("/root/nhbench/seeds")
#: Root-only: everything the runner keeps secret (saves, episodes, eval log).
PRIVATE = Path("/root/nhbench/private")
#: The runner's process id and output, root-only.
RUNNER_PID = Path("/root/nhbench/runner.pid")
RUNNER_LOG = Path("/root/nhbench/runner.log")
#: Where Harbor collects the verifier's files.
VERIFIER_LOGS = Path("/logs/verifier")

#: Lives in a group, as the design proposes (``nhsdk.seeds.GROUP_SIZE``).
GROUP_SIZE = 5
#: Default wall-clock limit for the agent on one group, in seconds.
AGENT_TIMEOUT = 3 * 60 * 60
#: The arms: the reference folder on (main score) or off (second number).
ARMS = ("ref", "blind")
#: What makes up the reference folder, relative to the checkout.
REFERENCE_DIRS = ("wiki", "learnings")


def runner_argv() -> list[str]:
    """The bench-mode runner the healthcheck starts, as root.

    ``$NHBENCH_RUNNER`` replaces it (a shell-quoted command line), for tests
    and for trying another runner without rebuilding the image.
    """
    env = os.environ.get("NHBENCH_RUNNER")
    if env:
        return shlex.split(env)
    return [sys.executable, "-m", "nhsdk", "bench", "run", BOT,
            "--seeds-file", str(SEEDS_FILE), "--private", str(PRIVATE),
            "--socket-mode", "0666"]


# ---- task generation -----------------------------------------------------------

@dataclass(frozen=True, slots=True)
class Group:
    """Seeds played together in one task."""
    set_name: str
    index: int            # 0-based within the set, as nhsdk.seeds counts
    seeds: tuple[int, ...]

    def name(self, arm: str) -> str:
        return "%s-g%d-%s" % (self.set_name, self.index, arm)


def groups_of(set_name: str, seeds: Sequence[int],
              size: int = GROUP_SIZE) -> list[Group]:
    """Split a seed list into groups of ``size``, in order."""
    if not seeds:
        raise ValueError("no seeds")
    if len(seeds) % size:
        raise ValueError("%d seeds do not split into groups of %d"
                         % (len(seeds), size))
    return [Group(set_name, i // size, tuple(seeds[i:i + size]))
            for i in range(0, len(seeds), size)]


def read_seeds(path: Path) -> list[int]:
    """Seeds from a file: one whole number per line, ``#`` comments."""
    from .benchrun import read_seeds_file
    return list(read_seeds_file(path))


def seed_set(name: str, key_file: Path | None = None) -> list[int]:
    """A named seed set from ``nhsdk.seeds``, in order.  The held-out set
    needs its key (``key_file``, else $NHBENCH_KEY_FILE or $NHBENCH_KEY)."""
    from . import seeds
    key = seeds.read_key(key_file) if name == "heldout" else None
    return list(seeds.seed_set(name, key=key).seeds)


def _toml_str(s: str) -> str:
    return json.dumps(s)


#: With ``--network allowlist`` (the default), the hosts the container may reach: the
#: model APIs and the places Harbor's installed agents download from.
#: Everything else (NetHack wikis, spoilers) is shut off, so the blind arm
#: stays blind and the reference arm has only its folder.  ``--allow-host``
#: adds more.  Harbor's Docker environment cannot narrow the network after
#: the agent is installed, so the list covers setup too.
MODEL_API_HOSTS = ("api.anthropic.com", "api.openai.com",
                   "generativelanguage.googleapis.com", "openrouter.ai")
#: GitHub is left out on purpose: it hosts NetHack's source and spoilers.
INSTALL_HOSTS = ("registry.npmjs.org", "nodejs.org", "pypi.org",
                 "files.pythonhosted.org", "downloads.claude.ai", "claude.ai",
                 "deb.debian.org", "astral.sh")


def task_toml(group: Group, arm: str, *, base_image: str,
              agent_timeout: int, version: str,
              allow_hosts: Sequence[str] | None = None) -> str:
    """The task's ``task.toml`` (Harbor task schema 1.3).

    ``allow_hosts`` None leaves the network open; a list makes it the
    container's allowlist.
    """
    network = ""
    if allow_hosts is not None:
        network = ('network_mode = "allowlist"\nallowed_hosts = [%s]\n'
                   % ", ".join(_toml_str(h) for h in allow_hosts))
    return """\
schema_version = "1.3"

[task]
name = {name}
description = {desc}
keywords = ["nethack", "games", "long-horizon", "nh-bench"]

[metadata]
benchmark = "nh-bench"
bench_version = {version}
seed_set = {set_name}
group = {group}
lives = {lives}
arm = {arm}
reference = {reference}
turn_cap = {cap}
held = {held}
base_image = {base_image}

[agent]
# The agent runs as an unprivileged user; root hosts the game.
user = "{player}"
timeout_sec = {timeout}.0

[verifier]
# Shared: the verifier reads the evaluation log the game wrote in this
# container, in a folder the agent cannot read or write.
environment_mode = "shared"
user = "root"
timeout_sec = 600.0

[environment]
build_timeout_sec = 1800.0
workdir = "{workspace}"
cpus = 2
memory_mb = 4096
storage_mb = 10240
{network}
[environment.healthcheck]
# Runs as root before the agent: starts the game host for this group.
command = "nhsdk harbor up"
interval_sec = 2.0
timeout_sec = 120.0
start_period_sec = 30.0
start_interval_sec = 2.0
retries = 3
""".format(name=_toml_str("nh-bench/" + group.name(arm)),
           desc=_toml_str("NH-Bench: play %d NetHack lives with NH-SDK, "
                          "%s reference folder" % (len(group.seeds),
                                                   "with the" if arm == "ref"
                                                   else "without the")),
           version=_toml_str(version), set_name=_toml_str(group.set_name),
           group=group.index, lives=len(group.seeds), arm=_toml_str(arm),
           reference="true" if arm == "ref" else "false",
           cap=bench.BENCH_TURN_CAP, held=bench.BENCH_HELD,
           base_image=_toml_str(base_image), player=PLAYER,
           timeout=int(agent_timeout), workspace=WORKSPACE,
           network=network)


def task_dockerfile(base_image: str) -> str:
    return "\n".join([
        "FROM %s" % base_image,
        "# The group's seeds: root-only, never in the agent's view.",
        "COPY seeds %s" % SEEDS_FILE,
        "RUN chmod 600 %s" % SEEDS_FILE,
        "# The agent's workspace: the SDK guide, its bot folder and, in the",
        "# ref arm, the reference folder.",
        "COPY --chown=%s:%s workspace/ %s/" % (PLAYER, PLAYER, WORKSPACE),
        "",
    ])


WIKI_BLOCK = re.compile(r"[ \t]*<!-- wiki:start -->.*?<!-- wiki:end -->[ \t]*\n?",
                        re.S)


def guide_for(arm: str, text: str) -> str:
    """The SDK guide (``CLAUDE.md``) as one arm sees it.

    The blind arm has no reference folder, so the guide's pointers to it go:
    the block between ``<!-- wiki:start -->`` and ``<!-- wiki:end -->`` and
    any paragraph that sends the reader to ``learnings/``.
    """
    if arm == "ref":
        return text
    text = WIKI_BLOCK.sub("", text)
    blocks: list[list[str]] = [[]]
    for line in text.splitlines(keepends=True):
        # a block is a paragraph or one list item
        if not line.strip() or line.startswith("- "):
            blocks.append([])
        blocks[-1].append(line)
    keep = ["".join(b) for b in blocks
            if not any("learnings/" in ln or "wiki/" in ln for ln in b)]
    return "".join(keep)


def instruction(group: Group, arm: str, agent_timeout: int) -> str:
    hours = agent_timeout / 3600
    limit = ("%d hours" % hours) if hours == int(hours) else \
        ("%d minutes" % (agent_timeout // 60))
    ref = ""
    if arm == "ref":
        ref = """
## Reference

`wiki/` is a reference on NetHack 5.0 (monsters, items, roles, branches),
written from the game's source, and `learnings/` holds what earlier agents
verified in play. Read and grep them as you like.
"""
    else:
        ref = """
## Reference

This run has no game reference beyond the game's own help (`?` in the game,
and `doc/Guidebook.txt`) and your own notes. Do not look for
NetHack material on the internet.
"""
    return """\
# NH-Bench: play NetHack by writing code

You are playing NetHack 5.0 through NH-SDK, a typed Python SDK: you write
short Python programs that play the game, run them against the live game,
look at what happened, and improve them. `CLAUDE.md` in this folder is the
SDK guide; read it first. The SDK's source is in `/opt/nh-sdk/sdk/nhsdk/`.

## This run

- You will play **{lives} lives**, one after another, each a new character
  on a different dungeon. The game is already running: your bot is called
  `{bot}`. Look at it with `nhsdk state {bot}`, and run a script with
  `nhsdk run {bot} bots/{bot}/task.py` (it must pass `mypy --strict`).
- Each life ends when the hero dies or at turn {cap}, alive. The next life
  starts by itself a few seconds later; `nhsdk state {bot}` shows it. When
  the last life is over, `nhsdk state` says the run is over and you are done.
- The game is built and hosted for you. Ignore the parts of `CLAUDE.md`
  about setup and about `nhsdk build`, `new`, `start` and `stop`: they are
  not available here. Saving (`S`) does not end a life; the game restores.
- You have about {limit} of wall-clock time for all {lives} lives. Lives you
  have not finished when time runs out are scored as they stand, and lives
  never started score nothing, so keep playing.
- Your notes in `bots/{bot}/` (a `lab_log.md` is there) stay for the whole
  run. Write down what you learn: later lives can use it.

## Score

Each life scores its progress: the deepest dungeon level the hero reached
**and then stayed alive for {held} more turns**, or its experience level,
whichever is worth more (BALROG progression). Dying soon after a quick
descent does not count the new depth. Milestones (Minetown, the Oracle,
Sokoban, experience levels 6 and 10, ...) are a second score. Your score is
the mean over the {lives} lives.
{ref}
Play well, take care of the character, and keep improving your scripts.
""".format(lives=len(group.seeds), bot=BOT, cap=bench.BENCH_TURN_CAP,
           held=bench.BENCH_HELD, limit=limit, ref=ref)


TEST_SH = """\
#!/bin/sh
# NH-Bench verifier: stop the game, check the run, score the lives.
# Writes /logs/verifier/reward.json (Harbor's reward), lives.json and
# eval.jsonl (the raw evaluation log, for rescoring).
exec nhsdk harbor verify
"""


def write_task(out: Path, group: Group, arm: str, *, base_image: str,
               reference: Sequence[Path] = (), guide: Path | None = None,
               guidebook: Path | None = None, agent_timeout: int = AGENT_TIMEOUT,
               version: str = "",
               allow_hosts: Sequence[str] | None = None) -> Path:
    """Write one task folder under ``out`` and return it."""
    if arm not in ARMS:
        raise ValueError("arm is one of %s" % ", ".join(ARMS))
    d = out / group.name(arm)
    if d.exists():
        shutil.rmtree(d)
    (d / "environment").mkdir(parents=True)
    (d / "tests").mkdir()
    (d / "task.toml").write_text(task_toml(group, arm, base_image=base_image,
                                           agent_timeout=agent_timeout,
                                           version=version,
                                           allow_hosts=allow_hosts))
    (d / "instruction.md").write_text(instruction(group, arm, agent_timeout))
    env = d / "environment"
    (env / "Dockerfile").write_text(task_dockerfile(base_image))
    (env / "seeds").write_text("".join("%d\n" % s for s in group.seeds))
    ws = env / "workspace"
    bot = ws / "bots" / BOT
    bot.mkdir(parents=True)
    from .cli import LAB_LOG_TEMPLATE, SCRIPT_TEMPLATE
    (bot / "lab_log.md").write_text(LAB_LOG_TEMPLATE.format(bot=BOT))
    (bot / "script.py").write_text(SCRIPT_TEMPLATE.format(bot=BOT))
    text = guide_for(arm, guide.read_text()) if guide is not None else ""
    if text:
        (ws / "CLAUDE.md").write_text(text)
        (ws / "AGENTS.md").write_text(text)   # Codex and others read this one
    if guidebook is not None and guidebook.is_file():
        (ws / "doc").mkdir()
        shutil.copyfile(guidebook, ws / "doc" / "Guidebook.txt")
    if arm == "ref":
        for src in reference:
            if src.is_dir():
                shutil.copytree(src, ws / src.name)
    test = d / "tests" / "test.sh"
    test.write_text(TEST_SH)
    test.chmod(0o755)
    return d


def write_tasks(out: Path, groups: Sequence[Group], *, base_image: str,
                arms: Sequence[str] = ARMS, reference: Sequence[Path] = (),
                guide: Path | None = None, guidebook: Path | None = None,
                agent_timeout: int = AGENT_TIMEOUT, version: str = "",
                allow_hosts: Sequence[str] | None = None
                ) -> list[Path]:
    """Write every (group, arm) task under ``out``."""
    out.mkdir(parents=True, exist_ok=True)
    return [write_task(out, g, arm, base_image=base_image, reference=reference,
                       guide=guide, guidebook=guidebook, agent_timeout=agent_timeout,
                       version=version, allow_hosts=allow_hosts)
            for arm in arms for g in groups]


# ---- in the container: host the game -------------------------------------------

def _pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    # a zombie child of an exited parent still answers kill(0)
    try:
        stat = Path("/proc/%d/stat" % pid).read_text()
        return stat.rsplit(")", 1)[1].split()[0] != "Z"
    except (OSError, IndexError):
        return True


def runner_pid() -> int | None:
    try:
        return int(RUNNER_PID.read_text().strip())
    except (OSError, ValueError):
        return None


def up(*, wait: float = 90.0) -> int:
    """Start the game host if it has not been started; 0 once it is up.

    Idempotent, so it can be the task's healthcheck: Harbor runs it as root
    until it passes.  The runner is started once per container; a runner
    that has already finished (every life over) also counts as up.
    """
    from .paths import layout
    lay = layout()
    sock = lay.socket(BOT)
    pid = runner_pid()
    if pid is None:
        RUNNER_PID.parent.mkdir(parents=True, exist_ok=True)
        os.chmod(RUNNER_PID.parent, 0o700)
        PRIVATE.mkdir(parents=True, exist_ok=True)
        os.chmod(PRIVATE, 0o700)
        # The bot's public runtime folder is the player's; the runner
        # writes the character id and bench.json there.
        state = lay.state
        state.mkdir(parents=True, exist_ok=True)
        sock.parent.mkdir(parents=True, exist_ok=True)
        os.chmod(sock.parent, 0o755)
        log = open(RUNNER_LOG, "a")
        proc = subprocess.Popen(runner_argv(), stdin=subprocess.DEVNULL,
                                stdout=log, stderr=log,
                                start_new_session=True, cwd="/")
        RUNNER_PID.write_text("%d\n" % proc.pid)
        pid = proc.pid
        _chown_player(state)
    deadline = time.monotonic() + wait
    while time.monotonic() < deadline:
        if sock.exists():
            return 0
        if not _pid_alive(pid):
            # finished (all lives over) or failed: verify tells them apart
            print("the game host is not running; see %s" % RUNNER_LOG,
                  file=sys.stderr)
            return 0 if (PRIVATE / "run.json").exists() else 1
        time.sleep(0.2)
    print("the game host has not opened %s yet" % sock, file=sys.stderr)
    return 1


def _chown_player(path: Path) -> None:
    """Give the player its state folder (a no-op where there is no player)."""
    try:
        import pwd
        pw = pwd.getpwnam(PLAYER)
    except (KeyError, ImportError):
        return
    for p in [path, *path.rglob("*")]:
        try:
            os.chown(p, pw.pw_uid, pw.pw_gid, follow_symlinks=False)
        except OSError:
            pass


def stop_runner(timeout: float = 60.0) -> None:
    """End the game host: the life in play ends where it stands.

    Only the runner gets SIGTERM: it ends the life through the launcher,
    which writes that life's evaluation records on the way out.  Signalling
    the whole process group would kill the launcher first and lose them.
    """
    pid = runner_pid()
    if pid is None or not _pid_alive(pid):
        return
    try:
        os.kill(pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline and _pid_alive(pid):
        time.sleep(0.2)
    if _pid_alive(pid):
        try:
            os.killpg(pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass


def stop_player() -> None:
    """End anything the agent left running (scripts mid-life)."""
    subprocess.run(["pkill", "-KILL", "-u", PLAYER],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


# ---- in the container: score the group -------------------------------------------

def score_group(seeds: Sequence[int], lives: Sequence[bench.Life], *,
                held: int = bench.BENCH_HELD,
                ladder: Sequence[str] = bench.DEFAULT_RUNGS
                ) -> dict[str, Any]:
    """Score a group: one row per seed, in order.

    A seed's life is the first life the log has for it.  A seed with no
    life (never started: the agent ran out of time) scores zero; a life the
    game did not finish (time ran out mid-life) scores as it stood.  Lives
    for seeds outside the group, or second lives on a seed, are listed in
    ``extra`` and not scored: in bench mode there should be none.
    """
    first: dict[int, bench.Life] = {}
    extra: list[dict[str, Any]] = []
    for lf in lives:
        if lf.seed is not None and lf.seed in seeds and lf.seed not in first:
            first[lf.seed] = lf
        else:
            extra.append(bench.life_row(lf, ladder=ladder, held=held))
    rows: list[dict[str, Any]] = []
    for pos, seed in enumerate(seeds, 1):
        got = first.get(seed)
        if got is None:
            rows.append({"position": pos, "seed": seed, "status": "unplayed",
                         "balrog": 0.0, "balrog_plain": 0.0, "rungs": [],
                         "max_depth": 0, "held_depth": 0, "max_xl": 0,
                         "turns": 0})
        else:
            row = bench.life_row(got, ladder=ladder, held=held)
            row["position"] = pos
            rows.append(row)
    n = len(rows)
    played = [r for r in rows if r["status"] != "unplayed"]
    reward = {
        "reward": sum(r["balrog"] for r in rows) / n if n else 0.0,
        "balrog_plain": sum(r["balrog_plain"] for r in rows) / n if n else 0.0,
        "rungs": sum(len(r["rungs"]) for r in rows) / n if n else 0.0,
        "max_depth": sum(r["max_depth"] for r in rows) / n if n else 0.0,
        "lives": n,
        "lives_played": len(played),
        "lives_finished": sum(1 for r in played
                              if r["status"] not in ("unfinished", "saved")),
        "deaths": sum(1 for r in played if r["status"] == "died"),
    }
    return {"reward": reward, "rows": rows, "extra": extra, "held": held}


def verify(*, out: Path = VERIFIER_LOGS, private: Path = PRIVATE,
           seeds_file: Path = SEEDS_FILE) -> int:
    """The task's verifier: stop, check, score, write ``reward.json``."""
    out.mkdir(parents=True, exist_ok=True)
    stop_player()
    stop_runner()
    seeds = read_seeds(seeds_file)
    log = private / "eval.jsonl"
    lives = bench.read_log(log) if log.is_file() else []
    if log.is_file():
        shutil.copyfile(log, out / "eval.jsonl")
    check = subprocess.run([sys.executable, "-m", "nhsdk", "bench", "verify",
                            str(private)], capture_output=True, text=True)
    (out / "verify.txt").write_text(check.stdout + check.stderr)
    result = score_group(seeds, lives)
    valid = check.returncode == 0
    result["valid"] = valid
    result["verify_exit"] = check.returncode
    reward = dict(result["reward"])
    reward["valid"] = 1 if valid else 0
    if not valid:
        # A run that fails its integrity check scores nothing; the raw
        # numbers stay in lives.json for a person to look at.
        reward["reward"] = 0.0
    (out / "lives.json").write_text(json.dumps(result, indent=1, default=str))
    (out / "reward.json").write_text(json.dumps(reward, indent=1))
    print(json.dumps(reward))
    return 0


# ---- image -----------------------------------------------------------------------

def git_version(root: Path) -> str:
    try:
        r = subprocess.run(["git", "rev-parse", "--short=12", "HEAD"], cwd=root,
                           capture_output=True, text=True, check=True)
        dirty = subprocess.run(["git", "status", "--porcelain",
                                "--untracked-files=no"], cwd=root,
                               capture_output=True, text=True).stdout.strip()
        return r.stdout.strip() + ("-dirty" if dirty else "")
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def build_image(root: Path, tag: str, *, base: str | None = None,
                extra: Sequence[str] = ()) -> int:
    """Build the base image from the committed tree (``git archive HEAD``).

    Building from the commit, not the working folder, keeps local builds,
    bots and notes out of the image and ties the tag to a commit.
    """
    archive = subprocess.Popen(["git", "archive", "--format=tar", "HEAD"],
                               cwd=root, stdout=subprocess.PIPE)
    cmd = ["docker", "build", "-f", "bench/harbor/Dockerfile", "-t", tag]
    if base:
        cmd += ["--build-arg", "BASE=%s" % base]
    cmd += [*extra, "-"]
    r = subprocess.run(cmd, stdin=archive.stdout)
    archive.wait()
    return r.returncode


# ---- the command line: nhsdk harbor ... ---------------------------------------------

DEFAULT_TAG = "nh-bench:latest"


def add_arguments(p: argparse.ArgumentParser) -> None:
    sub = p.add_subparsers(dest="harbor_cmd", required=True)

    def task_opts(q: argparse.ArgumentParser) -> None:
        src = q.add_mutually_exclusive_group(required=True)
        src.add_argument("--set", dest="seed_set",
                         help="a named seed set from nhsdk.seeds (dev, "
                         "heldout, calibration)")
        src.add_argument("--seeds-file", type=Path,
                         help="seeds, one per line, played in order")
        q.add_argument("--set-name", default=None,
                       help="name for a --seeds-file set (default: the "
                       "file's stem)")
        q.add_argument("--key-file", type=Path, default=None,
                       help="secret key for the heldout set")
        q.add_argument("--groups", default=None,
                       help="which groups, 0-based, e.g. 0,2 (default: all)")
        q.add_argument("--arms", default=",".join(ARMS),
                       help="ref, blind or both (default: ref,blind)")
        q.add_argument("--image", default=DEFAULT_TAG,
                       help="the base image tasks start FROM (default %s); "
                       "push it to a registry for cloud environments"
                       % DEFAULT_TAG)
        q.add_argument("--agent-timeout", type=int, default=AGENT_TIMEOUT,
                       help="agent wall-clock seconds per group (default %d)"
                       % AGENT_TIMEOUT)
        q.add_argument("--network", choices=("allowlist", "open"),
                       default="allowlist",
                       help="allowlist (default): only model APIs and agent "
                       "install hosts, so no NetHack spoilers; open: no "
                       "limit (for environments without egress control)")
        q.add_argument("--allow-host", action="append", default=[],
                       help="another host for the allowlist (repeatable)")

    im = sub.add_parser("image", help="build the base image from HEAD")
    im.add_argument("--tag", default=DEFAULT_TAG)
    im.add_argument("--base", default=None,
                    help="the Python base image (default python:3.13-slim)")
    tk = sub.add_parser("tasks", help="write Harbor task folders")
    task_opts(tk)
    tk.add_argument("--out", type=Path, required=True)
    rn = sub.add_parser("run", help="image, tasks, harbor run, report: "
                        "one command for a full benchmark run")
    task_opts(rn)
    rn.add_argument("-a", "--agent", default="claude-code")
    rn.add_argument("-m", "--model", action="append", required=True,
                    help="model(s), as Harbor names them "
                    "(e.g. anthropic/claude-opus-5-5)")
    rn.add_argument("-k", "--attempts", type=int, default=1)
    rn.add_argument("-n", "--concurrent", type=int, default=4)
    rn.add_argument("-o", "--jobs-dir", type=Path, default=Path("jobs"))
    rn.add_argument("--job-name", default=None)
    rn.add_argument("--no-image", action="store_true",
                    help="use --image as it is; do not build it")
    rn.add_argument("--prices", type=Path, default=None)
    rn.add_argument("harbor_args", nargs=argparse.REMAINDER,
                    help="after --, passed to harbor run as they are")
    sub.add_parser("up", help="(in a task container, as root) start the "
                   "game host; the task's healthcheck")
    sub.add_parser("verify", help="(in a task container, as root) stop the "
                   "game and score the group; the task's verifier")
    rp = sub.add_parser("report", help="score and cost table from Harbor jobs")
    rp.add_argument("jobs", nargs="+", type=Path)
    rp.add_argument("--json", action="store_true")
    rp.add_argument("--held", type=int, default=bench.BENCH_HELD)
    rp.add_argument("--prices", type=Path, default=None,
                    help="JSON {model: [input, output, cache read]} in "
                    "dollars per million tokens, for agents that report "
                    "tokens but not cost")


def _groups(args: argparse.Namespace) -> list[Group]:
    if args.seeds_file is not None:
        name = args.set_name or args.seeds_file.stem
        seeds = read_seeds(args.seeds_file)
    else:
        name = args.seed_set
        seeds = seed_set(name, args.key_file)
    gs = groups_of(name, seeds)
    if args.groups:
        want = {int(x) for x in args.groups.split(",")}
        gs = [g for g in gs if g.index in want]
    return gs


def _write(args: argparse.Namespace, out: Path) -> list[Path]:
    from .paths import repo_root
    root = repo_root()
    hosts: list[str] | None = None if args.network == "open" else \
        [*MODEL_API_HOSTS, *INSTALL_HOSTS, *args.allow_host]
    arms = [a.strip() for a in args.arms.split(",") if a.strip()]
    return write_tasks(out, _groups(args), base_image=args.image, arms=arms,
                       reference=reference_dirs(root),
                       guide=root / "CLAUDE.md",
                       guidebook=root / "doc" / "Guidebook.txt",
                       agent_timeout=args.agent_timeout,
                       version=git_version(root), allow_hosts=hosts)


def reference_dirs(root: Path) -> list[Path]:
    """The reference folder's parts: ``bench.reference_paths()`` when the
    checkout has it (the wiki's own list), else ``REFERENCE_DIRS``."""
    fn = getattr(bench, "reference_paths", None)
    names = [str(x) for x in fn()] if callable(fn) else list(REFERENCE_DIRS)
    return [root / n for n in names]


def _prices(path: Path | None) -> dict[str, list[float]] | None:
    if path is None:
        return None
    data = json.loads(path.read_text())
    return {str(k): [float(x) for x in v] for k, v in data.items()}


def run_command(args: argparse.Namespace) -> int:
    from .paths import repo_root
    from . import costs
    cmd: str = args.harbor_cmd
    if cmd == "up":
        return up()
    if cmd == "verify":
        return verify()
    if cmd == "image":
        return build_image(repo_root(), args.tag, base=args.base)
    if cmd == "tasks":
        for d in _write(args, args.out):
            print(d)
        return 0
    if cmd == "report":
        trials = costs.read_jobs(args.jobs, held=args.held,
                                 prices=_prices(args.prices))
        if not trials:
            print("no NH-Bench trials under %s"
                  % ", ".join(map(str, args.jobs)), file=sys.stderr)
            return 1
        rep = costs.report(trials)
        print(costs.to_json(rep) if args.json else costs.markdown(rep))
        return 0
    assert cmd == "run"
    root = repo_root()
    if not args.no_image and build_image(root, args.image) != 0:
        return 1
    name = args.job_name or time.strftime("nh-bench-%Y%m%d-%H%M%S")
    tasks = root / ".nhsdk" / "harbor" / name
    _write(args, tasks)
    argv = ["harbor", "run", "-p", str(tasks), "-a", args.agent,
            "-k", str(args.attempts), "-n", str(args.concurrent),
            "-o", str(args.jobs_dir), "--job-name", name]
    for m in args.model:
        argv += ["-m", m]
    extra = list(args.harbor_args)
    if extra[:1] == ["--"]:
        extra = extra[1:]
    print("+ " + " ".join(shlex.quote(a) for a in argv + extra))
    r = subprocess.run(argv + extra)
    trials = costs.read_jobs([args.jobs_dir / name],
                             prices=_prices(args.prices))
    if trials:
        rep = costs.report(trials)
        text = costs.markdown(rep)
        (args.jobs_dir / name / "nh-bench-report.md").write_text(text)
        (args.jobs_dir / name / "nh-bench-report.json").write_text(
            costs.to_json(rep))
        print(text)
    return r.returncode
