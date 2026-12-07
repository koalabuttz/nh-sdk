"""A Harbor agent that plays NH-Bench with a fixed script, no model.

It is a baseline and a smoke test for the packaging: it copies a bot script
into the task workspace and runs it with ``nhsdk run`` as the player, again
and again, until the run is over (``bench.json`` says ``over``) or a round
limit.  It spends nothing, so it reports zero tokens and zero cost.

    PYTHONPATH=bench/harbor harbor run -p TASKS \\
        -a scripted_agent:ScriptedAgent --ak script=bench/harbor/baselines/searcher.py

Harbor imports it from the host; the default script is the searcher
baseline next to it.
"""

from __future__ import annotations

import json
import shlex
from pathlib import Path
from typing import Any

from harbor.agents.base import BaseAgent
from harbor.environments.base import BaseEnvironment
from harbor.models.agent.context import AgentContext

HERE = Path(__file__).resolve().parent
WORKSPACE = "/home/player/nh-bench"
BOT = "player"


class ScriptedAgent(BaseAgent):
    def __init__(self, *args: Any, script: str | None = None,
                 rounds: int | str = 40, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.script = Path(script) if script else HERE / "baselines" / "searcher.py"
        self.rounds = int(rounds)

    @staticmethod
    def name() -> str:
        return "nh-bench-scripted"

    def version(self) -> str:
        return "1.0.0"

    async def setup(self, environment: BaseEnvironment) -> None:
        target = "%s/bots/%s/%s" % (WORKSPACE, BOT, self.script.name)
        await environment.upload_file(self.script, target)
        await environment.exec("chown player:player %s" % shlex.quote(target),
                               user="root")

    async def run(self, instruction: str, environment: BaseEnvironment,
                  context: AgentContext) -> None:
        context.n_input_tokens = 0
        context.n_output_tokens = 0
        context.n_cache_tokens = 0
        context.cost_usd = 0.0
        script = "bots/%s/%s" % (BOT, self.script.name)
        log: list[str] = []
        for i in range(self.rounds):
            state = await environment.exec(
                "cat $NHSDK_STATE/bots/%s/bench.json" % BOT, cwd=WORKSPACE)
            try:
                bench = json.loads(state.stdout or "{}")
            except ValueError:
                bench = {}
            log.append("round %d: %s" % (i, bench))
            if bench.get("state") in ("over", "stopped", "failed"):
                break
            if bench.get("state") == "between":
                await environment.exec("sleep 2")
                continue
            r = await environment.exec("nhsdk run %s %s" % (BOT, script),
                                       cwd=WORKSPACE, timeout_sec=1800)
            log.append((r.stdout or "")[-2000:])
            await environment.exec("sleep 2")
        (self.logs_dir / "scripted.log").write_text("\n".join(log))
        context.metadata = {"rounds": len(log)}
