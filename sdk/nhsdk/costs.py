"""NH-Bench results from Harbor jobs: score, cost, pairing by seed.

``nhsdk harbor report JOB_DIR ...`` reads the trials Harbor wrote (each
``result.json`` and the verifier's ``eval.jsonl``), rescored with the
current formulas in ``nhsdk.bench``, and prints for every configuration
(agent, model, arm):

- the headline (BALROG with held depth, per life, mean and 95% bootstrap
  interval), plain BALROG, ladder rungs and deepest level;
- the cost beside it: dollars and tokens per life and per group, as the
  agent reported them to Harbor (``AgentContext``), or from a price table
  for agents that report tokens only;
- the cost/score frontier: the configurations no other one beats on both
  score and cost per life (RuneBench reports cost beside score the same way);
- pairwise comparisons on the seeds both played: the mean difference per
  seed and how often a bootstrap over those seeds puts one ahead, so models
  are compared on the same games, not on different luck.

Everything is computed from files, so changing a formula in ``bench.py``
and re-running the report rescores old jobs.
"""

from __future__ import annotations

import json
import random
import re
import statistics
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from . import bench
from .harbor import score_group

TASK_NAME = re.compile(r"(?P<set>[a-z0-9_]+)-g(?P<group>\d+)-(?P<arm>ref|blind)$")


@dataclass(slots=True)
class Trial:
    """One Harbor trial of one NH-Bench group."""
    path: Path
    task: str
    set_name: str
    group: int
    arm: str
    agent: str
    model: str
    rows: list[dict[str, Any]]           # one per seed, in play order
    valid: bool
    input_tokens: int | None
    cache_tokens: int | None
    output_tokens: int | None
    cost_usd: float | None
    agent_seconds: float | None
    exception: str | None
    cost_source: str = "agent"           # "agent", "prices" or "none"

    @property
    def config(self) -> tuple[str, str, str]:
        return (self.agent, self.model, self.arm)

    @property
    def lives(self) -> int:
        return len(self.rows)


def _seconds(timing: Mapping[str, Any] | None) -> float | None:
    from datetime import datetime
    if not timing or not timing.get("started_at") or not timing.get("finished_at"):
        return None
    a = datetime.fromisoformat(str(timing["started_at"]))
    b = datetime.fromisoformat(str(timing["finished_at"]))
    return (b - a).total_seconds()


def _sum(values: Iterable[Any]) -> int | float | None:
    vs = [v for v in values if v is not None]
    return sum(vs) if vs else None


def read_trial(result_path: Path, *, held: int = bench.BENCH_HELD,
               prices: Mapping[str, Sequence[float]] | None = None
               ) -> Trial | None:
    """Read one trial folder; None if it is not an NH-Bench trial."""
    try:
        res = json.loads(result_path.read_text())
    except (OSError, ValueError):
        return None
    if not isinstance(res, dict) or "trial_name" not in res:
        return None
    task = str(res.get("task_name") or "").rsplit("/", 1)[-1]
    m = TASK_NAME.search(task)
    if m is None:
        return None
    d = result_path.parent
    info = res.get("agent_info") or {}
    mi = info.get("model_info") or {}
    model = str(mi.get("name") or "unknown")
    if mi.get("provider"):
        model = "%s/%s" % (mi["provider"], model)
    # Agent usage: single step on agent_result, multi-step per step.
    ctxs = [res["agent_result"]] if res.get("agent_result") else \
        [s["agent_result"] for s in res.get("step_results") or []
         if s.get("agent_result")]
    n_in = _sum(c.get("n_input_tokens") for c in ctxs)
    n_cache = _sum(c.get("n_cache_tokens") for c in ctxs)
    n_out = _sum(c.get("n_output_tokens") for c in ctxs)
    cost = _sum(c.get("cost_usd") for c in ctxs)
    source = "agent"
    if cost is None:
        cost, source = price(model, n_in, n_cache, n_out, prices), "prices"
        if cost is None:
            source = "none"
    # Lives: rescore the raw log when it is there, else take the verifier's.
    lives_json = d / "verifier" / "lives.json"
    eval_log = d / "verifier" / "eval.jsonl"
    rows: list[dict[str, Any]] = []
    valid = False
    if lives_json.is_file():
        verdict = json.loads(lives_json.read_text())
        valid = bool(verdict.get("valid"))
        seeds = [int(r["seed"]) for r in verdict.get("rows", [])]
        if eval_log.is_file() and seeds:
            rows = score_group(seeds, bench.read_log(eval_log), held=held)["rows"]
        else:
            rows = list(verdict.get("rows", []))
    exc = res.get("exception_info")
    return Trial(path=d, task=task, set_name=m["set"], group=int(m["group"]),
                 arm=m["arm"], agent=str(info.get("name") or "unknown"),
                 model=model, rows=rows, valid=valid,
                 input_tokens=None if n_in is None else int(n_in),
                 cache_tokens=None if n_cache is None else int(n_cache),
                 output_tokens=None if n_out is None else int(n_out),
                 cost_usd=None if cost is None else float(cost),
                 agent_seconds=_seconds(res.get("agent_execution")),
                 exception=exc.get("exception_type") if exc else None,
                 cost_source=source)


def price(model: str, n_in: Any, n_cache: Any, n_out: Any,
          prices: Mapping[str, Sequence[float]] | None) -> float | None:
    """Dollars from a price table: model -> [input, output, cache read]
    per million tokens.  ``n_in`` includes cached tokens, as Harbor counts.
    """
    if not prices or n_in is None or n_out is None:
        return None
    p = prices.get(model) or prices.get(model.rsplit("/", 1)[-1])
    if p is None:
        return None
    cache = int(n_cache or 0)
    cache_rate = p[2] if len(p) > 2 else p[0]
    return ((int(n_in) - cache) * p[0] + cache * cache_rate
            + int(n_out) * p[1]) / 1e6


def read_jobs(paths: Sequence[Path], *, held: int = bench.BENCH_HELD,
              prices: Mapping[str, Sequence[float]] | None = None
              ) -> list[Trial]:
    """Every NH-Bench trial under the given job (or trial) folders."""
    out: list[Trial] = []
    seen: set[Path] = set()
    for p in paths:
        files = [p] if p.is_file() else sorted(p.rglob("result.json"))
        for f in files:
            if f.resolve() in seen:
                continue
            seen.add(f.resolve())
            t = read_trial(f, held=held, prices=prices)
            if t is not None:
                out.append(t)
    return out


# ---- the report ------------------------------------------------------------------

@dataclass(slots=True)
class Config:
    agent: str
    model: str
    arm: str
    trials: list[Trial] = field(default_factory=list)

    @property
    def label(self) -> str:
        return "%s %s [%s]" % (self.model, self.agent, self.arm)

    def rows(self) -> list[dict[str, Any]]:
        return [r for t in self.trials if t.valid for r in t.rows]

    def per_seed(self) -> dict[int, float]:
        """Headline per seed, averaged over the attempts on that seed."""
        by: dict[int, list[float]] = {}
        for r in self.rows():
            by.setdefault(int(r["seed"]), []).append(float(r["balrog"]))
        return {s: statistics.fmean(v) for s, v in by.items()}

    def cost_per_life(self) -> float | None:
        costs = [t.cost_usd for t in self.trials]
        if not self.trials or any(c is None for c in costs):
            return None
        lives = sum(t.lives for t in self.trials)
        return sum(c for c in costs if c is not None) / lives if lives else None


def configs(trials: Sequence[Trial]) -> list[Config]:
    by: dict[tuple[str, str, str], Config] = {}
    for t in trials:
        by.setdefault(t.config, Config(*t.config)).trials.append(t)
    return sorted(by.values(), key=lambda c: (c.arm != "ref", c.model, c.agent))


def frontier(points: Sequence[tuple[str, float, float]]) -> list[str]:
    """Labels on the cost/score frontier: (label, cost, score) points that
    no other point matches or beats on both, cheaper or better on one."""
    out = []
    for lab, c, s in points:
        dominated = any((c2 <= c and s2 >= s) and (c2 < c or s2 > s)
                        for lab2, c2, s2 in points if lab2 != lab)
        if not dominated:
            out.append(lab)
    return out


@dataclass(frozen=True, slots=True)
class Pair:
    a: str
    b: str
    seeds: int
    diff: float            # mean of a - b per shared seed
    low: float
    high: float
    p_a_ahead: float       # share of bootstrap resamples where a > b


def paired(a: Config, b: Config, *, reps: int = 2000, seed: int = 1) -> Pair | None:
    sa, sb = a.per_seed(), b.per_seed()
    shared = sorted(set(sa) & set(sb))
    if not shared:
        return None
    diffs = [sa[s] - sb[s] for s in shared]
    rng = random.Random(seed)
    means = sorted(statistics.fmean(rng.choices(diffs, k=len(diffs)))
                   for _ in range(reps))
    ahead = sum(1 for m in means if m > 0) / reps
    return Pair(a.label, b.label, len(shared), statistics.fmean(diffs),
                means[int(0.025 * reps)], means[min(reps - 1, int(0.975 * reps))],
                ahead)


def report(trials: Sequence[Trial]) -> dict[str, Any]:
    """Every number of the report, as plain data."""
    cfgs = configs(trials)
    table: list[dict[str, Any]] = []
    for c in cfgs:
        rows = c.rows()
        lives = len(rows)
        ts = c.trials
        tok_in = _sum(t.input_tokens for t in ts)
        tok_out = _sum(t.output_tokens for t in ts)
        all_lives = sum(t.lives for t in ts)
        table.append({
            "config": c.label, "agent": c.agent, "model": c.model, "arm": c.arm,
            "trials": len(ts),
            "invalid_trials": sum(1 for t in ts if not t.valid),
            "exceptions": sorted({t.exception for t in ts if t.exception}),
            "lives": lives,
            "unplayed": sum(1 for r in rows if r.get("status") == "unplayed"),
            "seeds": len(c.per_seed()),
            "balrog": bench.bootstrap([float(r["balrog"]) for r in rows]),
            "balrog_plain": bench.bootstrap([float(r["balrog_plain"]) for r in rows]),
            "rungs": bench.bootstrap([float(len(r["rungs"])) for r in rows]),
            "max_depth": bench.bootstrap([float(r["max_depth"]) for r in rows]),
            "cost_usd": _sum(t.cost_usd for t in ts),
            "cost_per_life": c.cost_per_life(),
            "cost_sources": sorted({t.cost_source for t in ts}),
            "input_tokens_per_life": tok_in / all_lives if tok_in is not None and all_lives else None,
            "output_tokens_per_life": tok_out / all_lives if tok_out is not None and all_lives else None,
            "agent_hours": (_sum(t.agent_seconds for t in ts) or 0) / 3600,
        })
    fronts: dict[str, list[str]] = {}
    pairs: list[Pair] = []
    for arm in sorted({c.arm for c in cfgs}):
        pts = [(r["config"], r["cost_per_life"], r["balrog"].mean)
               for r in table if r["arm"] == arm and r["cost_per_life"] is not None]
        fronts[arm] = frontier(pts)
        arm_cfgs = [c for c in cfgs if c.arm == arm]
        for i, a in enumerate(arm_cfgs):
            for b in arm_cfgs[i + 1:]:
                p = paired(a, b)
                if p is not None:
                    pairs.append(p)
    # the wiki's effect: the same agent and model, ref against blind
    for c in cfgs:
        if c.arm != "ref":
            continue
        for d in cfgs:
            if d.arm == "blind" and (d.agent, d.model) == (c.agent, c.model):
                p = paired(c, d)
                if p is not None:
                    pairs.append(p)
    return {"configs": table, "frontier": fronts, "pairs": pairs}


def _money(x: float | None) -> str:
    return "n/a" if x is None else ("$%.2f" % x if x >= 1 else "$%.3f" % x)


def _tok(x: float | None) -> str:
    if x is None:
        return "n/a"
    return "%.1fM" % (x / 1e6) if x >= 1e6 else "%.0fk" % (x / 1e3)


def markdown(rep: Mapping[str, Any]) -> str:
    """The report as Markdown tables."""
    out = ["# NH-Bench results", ""]
    for arm, title in (("ref", "Main score (reference folder on)"),
                       ("blind", "Second number (no reference folder)")):
        rows = [r for r in rep["configs"] if r["arm"] == arm]
        if not rows:
            continue
        front = set(rep["frontier"].get(arm, []))
        out += ["## %s" % title, "",
                "| Model | Agent | Score per life (95% CI) | Plain BALROG | "
                "Rungs | Deepest | Lives | $ per life | $ total | "
                "Tokens in/out per life | Agent hours | Frontier |",
                "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for r in sorted(rows, key=lambda r: -r["balrog"].mean):
            b = r["balrog"]
            note = []
            if r["unplayed"]:
                note.append("%d unplayed" % r["unplayed"])
            if r["invalid_trials"]:
                note.append("%d invalid" % r["invalid_trials"])
            lives = "%d%s" % (r["lives"], " (%s)" % ", ".join(note) if note else "")
            cost = _money(r["cost_per_life"])
            if "prices" in r["cost_sources"]:
                cost += "*"
            out.append("| %s | %s | %.4f [%.4f, %.4f] | %.4f | %.2f | %.1f | %s "
                       "| %s | %s | %s / %s | %.1f | %s |"
                       % (r["model"], r["agent"], b.mean, b.low, b.high,
                          r["balrog_plain"].mean, r["rungs"].mean,
                          r["max_depth"].mean, lives, cost,
                          _money(r["cost_usd"]),
                          _tok(r["input_tokens_per_life"]),
                          _tok(r["output_tokens_per_life"]), r["agent_hours"],
                          "yes" if r["config"] in front else ""))
        out.append("")
    if any("prices" in r["cost_sources"] for r in rep["configs"]):
        out += ["\\* cost from the price table, not reported by the agent.", ""]
    if rep["pairs"]:
        out += ["## Paired by seed", "",
                "Mean difference in score per life on the seeds both played, "
                "with a 95% bootstrap interval over those seeds.", "",
                "| A | B | Shared seeds | A − B | 95% CI | A ahead in |",
                "|---|---|---|---|---|---|"]
        for p in rep["pairs"]:
            out.append("| %s | %s | %d | %+.4f | [%+.4f, %+.4f] | %.0f%% |"
                       % (p.a, p.b, p.seeds, p.diff, p.low, p.high,
                          100 * p.p_a_ahead))
        out.append("")
    return "\n".join(out)


def to_json(rep: Mapping[str, Any]) -> str:
    def enc(o: Any) -> Any:
        if isinstance(o, (bench.Mean, Pair)):
            return {k: getattr(o, k) for k in o.__slots__}
        raise TypeError(type(o).__name__)
    return json.dumps(rep, default=enc, indent=1)
