"""Tests for the Harbor packaging (nhsdk.harbor) and the cost report
(nhsdk.costs), on hand-written tasks, logs and Harbor job folders.

The end-to-end check (a Harbor job in Docker with the scripted agent) is
described in doc/nh-sdk/harbor.md; it needs Docker and the harbor package.
"""

from __future__ import annotations

import json
import tomllib
from pathlib import Path
from typing import Any

import pytest

from nhsdk import bench, costs, harbor
from nhsdk.progress import value


def _life(label: str, seed: int, depth: int, turn_reached: int, end: int,
          how: str = "died") -> list[dict[str, Any]]:
    recs: list[dict[str, Any]] = [
        {"life": label, "ev": "start", "turn": 1, "seed": seed, "xl": 1,
         "turn_cap": 5000, "role": "Valkyrie"},
        {"life": label, "ev": "level", "turn": 1, "dnum": 0, "dlevel": 1,
         "dungeon": "The Dungeons of Doom", "depth": 1, "special": None},
    ]
    if depth > 1:
        recs.append({"life": label, "ev": "level", "turn": turn_reached,
                     "dnum": 0, "dlevel": depth,
                     "dungeon": "The Dungeons of Doom", "depth": depth,
                     "special": None})
    recs.append({"life": label, "ev": "end", "turn": end, "how": how,
                 "killer": "killed by a jackal", "helpless": None,
                 "repeat": 0, "occupation": None, "depth": depth,
                 "maxdepth": depth, "maxxl": 1})
    return recs


def _log(*lives: list[dict[str, Any]]) -> str:
    return "".join(json.dumps(r) + "\n" for recs in lives for r in recs)


# ---- groups and tasks -------------------------------------------------------

def test_groups_split_in_order() -> None:
    gs = harbor.groups_of("dev", list(range(10)))
    assert [g.index for g in gs] == [0, 1]
    assert gs[1].seeds == (5, 6, 7, 8, 9)
    assert gs[0].name("ref") == "dev-g0-ref"
    with pytest.raises(ValueError):
        harbor.groups_of("dev", [1, 2, 3])


def test_blind_guide_drops_reference_pointers() -> None:
    text = ("# Guide\n\nIntro.\n\nRead `learnings/` first.\n\n"
            "<!-- wiki:start -->\nSee `wiki/`.\n<!-- wiki:end -->\n\n"
            "- keep this item\n- see `learnings/x.md` for\n  more\n"
            "- and this one\n")
    blind = harbor.guide_for("blind", text)
    assert "learnings/" not in blind and "wiki" not in blind
    assert "keep this item" in blind and "and this one" in blind
    assert "Intro." in blind
    assert harbor.guide_for("ref", text) == text


def test_write_task(tmp_path: Path) -> None:
    ref = tmp_path / "learnings"
    ref.mkdir()
    (ref / "survival.md").write_text("eat\n")
    guide = tmp_path / "CLAUDE.md"
    guide.write_text("# G\n\nRead `learnings/` now.\n\nPlay.\n")
    (g,) = harbor.groups_of("calibration", [101, 102, 103, 104, 105])
    out = tmp_path / "tasks"
    ref_dir, blind_dir = harbor.write_tasks(
        out, [g], base_image="nh-bench:test", reference=[ref], guide=guide,
        agent_timeout=3600, version="abc",
        allow_hosts=["api.anthropic.com"])
    conf = tomllib.loads((blind_dir / "task.toml").read_text())
    assert conf["task"]["name"] == "nh-bench/calibration-g0-blind"
    assert conf["agent"]["user"] == "player"
    assert conf["agent"]["timeout_sec"] == 3600
    assert conf["verifier"]["environment_mode"] == "shared"
    assert conf["environment"]["network_mode"] == "allowlist"
    assert conf["environment"]["allowed_hosts"] == ["api.anthropic.com"]
    assert conf["environment"]["healthcheck"]["command"] == "nhsdk harbor up"
    assert conf["metadata"]["turn_cap"] == bench.BENCH_TURN_CAP
    env = blind_dir / "environment"
    assert (env / "seeds").read_text() == "101\n102\n103\n104\n105\n"
    assert "FROM nh-bench:test" in (env / "Dockerfile").read_text()
    assert not (env / "workspace" / "learnings").exists()
    assert "learnings/" not in (env / "workspace" / "CLAUDE.md").read_text()
    assert (env / "workspace" / "bots" / "player" / "lab_log.md").is_file()
    assert (ref_dir / "environment" / "workspace" / "learnings" /
            "survival.md").is_file()
    assert "learnings/" in (ref_dir / "environment" / "workspace" /
                            "CLAUDE.md").read_text()
    assert (blind_dir / "tests" / "test.sh").stat().st_mode & 0o111
    # the instruction never names a seed
    text = (blind_dir / "instruction.md").read_text()
    assert "101" not in text and "5 lives" in text
    open_conf = tomllib.loads(harbor.task_toml(
        g, "ref", base_image="x", agent_timeout=60, version=""))
    assert "network_mode" not in open_conf["environment"]


# ---- scoring a group ----------------------------------------------------------

def test_score_group_counts_unplayed_as_zero() -> None:
    lives = bench.read_lines(_log(
        _life("a", 11, 4, 100, 2000),        # Dlvl 4 held 1,900 turns
        _life("b", 12, 6, 1800, 2000),       # Dlvl 6 not held
    ).splitlines())
    got = harbor.score_group([11, 12, 13], lives)
    rows = got["rows"]
    assert [r["status"] for r in rows] == ["died", "died", "unplayed"]
    assert rows[0]["balrog"] == pytest.approx(value("Dlvl:4"))
    assert rows[1]["balrog"] == pytest.approx(value("Dlvl:1"))
    r = got["reward"]
    assert r["reward"] == pytest.approx(
        (value("Dlvl:4") + value("Dlvl:1")) / 3)
    assert r["lives"] == 3 and r["lives_played"] == 2 and r["deaths"] == 2


def test_score_group_ignores_strays() -> None:
    lives = bench.read_lines(_log(_life("a", 99, 3, 10, 900),
                                  _life("b", 11, 2, 10, 900),
                                  _life("c", 11, 9, 10, 900)).splitlines())
    got = harbor.score_group([11], lives)
    assert got["rows"][0]["life"] == "b"
    assert sorted(e["life"] for e in got["extra"]) == ["a", "c"]


# ---- reading Harbor jobs -------------------------------------------------------

def _trial(job: Path, name: str, task: str, model: str, seeds: list[int],
           depths: list[int], cost: float | None,
           tokens: tuple[int, int, int] = (1_000_000, 800_000, 20_000)
           ) -> None:
    d = job / name
    (d / "verifier").mkdir(parents=True)
    provider, _, short = model.partition("/")
    (d / "result.json").write_text(json.dumps({
        "trial_name": name, "task_name": "nh-bench/" + task,
        "agent_info": {"name": "claude-code", "version": "1",
                       "model_info": {"name": short, "provider": provider}},
        "agent_result": {"n_input_tokens": tokens[0],
                         "n_cache_tokens": tokens[1],
                         "n_output_tokens": tokens[2], "cost_usd": cost},
        "verifier_result": {"rewards": {"reward": 0.0}},
        "agent_execution": {"started_at": "2026-12-07T00:00:00+00:00",
                            "finished_at": "2026-12-07T01:30:00+00:00"},
    }))
    recs = [_life("%s-%d" % (name, s), s, dep, 10, 3000)
            for s, dep in zip(seeds, depths)]
    (d / "verifier" / "eval.jsonl").write_text(_log(*recs))
    (d / "verifier" / "lives.json").write_text(json.dumps({
        "valid": True, "rows": [{"seed": s} for s in seeds]}))


def test_report_pairs_by_seed_and_marks_the_frontier(tmp_path: Path) -> None:
    job = tmp_path / "job"
    seeds = [1, 2, 3, 4, 5]
    _trial(job, "t1", "dev-g0-ref", "anthropic/big", seeds, [5, 6, 5, 7, 6], 10.0)
    _trial(job, "t2", "dev-g0-ref", "anthropic/small", seeds, [3, 2, 4, 3, 2], 2.0)
    _trial(job, "t3", "dev-g0-ref", "anthropic/worse", seeds, [2, 2, 2, 2, 2], 4.0)
    _trial(job, "t4", "dev-g0-blind", "anthropic/big", seeds, [4, 4, 4, 4, 4], 9.0)
    (job / "result.json").write_text(json.dumps({"id": "job"}))  # job-level
    trials = costs.read_jobs([job])
    assert len(trials) == 4
    rep = costs.report(trials)
    rows = {(r["model"], r["arm"]): r for r in rep["configs"]}
    big = rows[("anthropic/big", "ref")]
    assert big["lives"] == 5 and big["cost_per_life"] == pytest.approx(2.0)
    assert big["balrog"].mean == pytest.approx(
        sum(value("Dlvl:%d" % d) for d in [5, 6, 5, 7, 6]) / 5)
    assert big["agent_hours"] == pytest.approx(1.5)
    assert big["input_tokens_per_life"] == pytest.approx(200_000)
    assert sorted(rep["frontier"]["ref"]) == sorted(
        [big["config"], rows[("anthropic/small", "ref")]["config"]])
    pairs = {(p.a, p.b): p for p in rep["pairs"]}
    p = pairs[(big["config"], rows[("anthropic/small", "ref")]["config"])]
    assert p.seeds == 5 and p.diff > 0 and p.p_a_ahead == 1.0
    wiki = pairs[(big["config"], rows[("anthropic/big", "blind")]["config"])]
    assert wiki.diff > 0
    md = costs.markdown(rep)
    assert "Main score" in md and "Second number" in md and "Paired" in md
    json.loads(costs.to_json(rep))


def test_price_table_fills_missing_cost(tmp_path: Path) -> None:
    job = tmp_path / "job"
    _trial(job, "t1", "dev-g0-ref", "openai/m", [1, 2, 3, 4, 5],
           [1, 1, 1, 1, 1], None)
    (t,) = costs.read_jobs([job], prices={"m": [2.0, 10.0, 0.5]})
    # 200k uncached at $2, 800k cached at $0.50, 20k out at $10
    assert t.cost_usd == pytest.approx(0.4 + 0.4 + 0.2)
    assert t.cost_source == "prices"
    (u,) = costs.read_jobs([job])
    assert u.cost_usd is None and u.cost_source == "none"


def test_frontier() -> None:
    pts = [("a", 1.0, 0.01), ("b", 2.0, 0.03), ("c", 3.0, 0.02),
           ("d", 2.0, 0.03)]
    assert costs.frontier(pts) == ["a", "b", "d"]
