"""Tests for the evaluation log and the scorer.

The scorer tests use hand-written records.  The live tests play real games,
so they need `nhsdk build` and skip without it.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from nhsdk import AckNeed, Game, KeyNeed, YnNeed, bench, settle
from nhsdk.paths import layout
from nhsdk.progress import value
from nhsdk.transport import check_turn_cap

from test_seed import _create

live = pytest.mark.skipif(not (layout().is_built() and layout().is_staged()),
                          reason="needs `nhsdk build`")


def _lines(*recs: dict[str, object]) -> list[str]:
    return [json.dumps(r) for r in recs]


def _level(life: str, depth: int, turn: int, dnum: int = 0,
           dungeon: str = "The Dungeons of Doom") -> dict[str, object]:
    rec: dict[str, object] = {"ev": "level", "turn": turn, "dnum": dnum,
                              "dlevel": depth, "dungeon": dungeon,
                              "depth": depth, "special": None}
    if life:
        rec["life"] = life
    return rec


# ---- the scorer, on hand-written records ---------------------------------

def test_balrog_takes_the_better_ladder() -> None:
    lives = bench.read_lines(_lines(
        {"life": "a", "ev": "start", "turn": 1, "seed": 5, "xl": 1},
        _level("a", 1, 1), _level("a", 5, 900),
        {"life": "a", "ev": "xl", "turn": 400, "xl": 6},
        {"life": "a", "ev": "end", "turn": 1000, "how": "died",
         "killer": "killed by a soldier ant", "helpless": None, "repeat": 0,
         "occupation": None, "depth": 5, "maxdepth": 5, "maxxl": 6},
    ))
    (a,) = lives
    assert a.seed == 5 and a.status == "died" and a.turns == 1000
    assert bench.max_depth(a) == 5 and bench.max_xl(a) == 6
    assert bench.balrog(a) == pytest.approx(value("Xp:6"))   # 0.0369 > 0.0265
    assert bench.balrog(a, at=500) == pytest.approx(value("Xp:6"))
    assert bench.balrog(a, at=300) == 0.0                    # Dlvl 1, XL 1
    assert bench.death_class(a) == "fight"


def test_held_depth_needs_the_hero_to_live_on() -> None:
    (a,) = bench.read_lines(_lines(
        _level("d", 1, 1), _level("d", 2, 50), _level("d", 10, 400),
        {"life": "d", "ev": "end", "turn": 450, "how": "died",
         "killer": "killed by a soldier ant"},
    ))
    assert bench.max_depth(a) == 10
    assert bench.max_depth(a, held=420) == 1     # died 400 turns after Dlvl 2
    assert bench.max_depth(a, held=300) == 2     # but 50 more on Dlvl 10
    assert bench.balrog(a) == pytest.approx(value("Dlvl:10"))


def test_headline_is_held_depth() -> None:
    """A dive that dies fast scores nothing; plain BALROG is still shown."""
    diver, steady = bench.read_lines(_lines(
        _level("dive", 1, 1), _level("dive", 2, 50), _level("dive", 10, 400),
        {"life": "dive", "ev": "end", "turn": 450, "how": "died",
         "killer": "killed by a soldier ant"},
        _level("cap", 1, 1), _level("cap", 4, 3000), _level("cap", 5, 4600),
        {"life": "cap", "ev": "end", "turn": 5000, "how": "cap"},
    ))
    assert bench.BENCH_HELD == 500
    d = bench.life_row(diver)
    assert d["balrog"] == 0.0 and d["held_depth"] == 1
    assert d["balrog_plain"] == pytest.approx(value("Dlvl:10"))
    c = bench.life_row(steady)        # Dlvl 5 came too late in the cap
    assert c["held_depth"] == 4 and c["max_depth"] == 5
    assert c["balrog"] == pytest.approx(value("Dlvl:4"))
    s = bench.summarize([diver, steady])
    assert s["held"] == 500 and s["balrog"].mean < s["balrog_plain"].mean
    assert bench.summarize([diver], held=None)["balrog"].mean \
        == pytest.approx(value("Dlvl:10"))


def test_ladder_counts_reaching_the_oracle() -> None:
    (a,) = bench.read_lines(_lines(
        {"life": "o", "ev": "start", "turn": 1},
        {"life": "o", "ev": "ach", "turn": 300, "id": 15, "name": "mines"},
        {"life": "o", "ev": "ach", "turn": 900, "id": 24, "name": "rank2"},
        {"life": "o", "ev": "oracle", "turn": 1200},
        {"life": "o", "ev": "end", "turn": 5000, "how": "cap"},
    ))
    assert bench.rungs(a) == ["rank2", "oracle"]      # Mines entry is off
    assert bench.rungs(a, at=1000) == ["rank2"]
    assert a.status == "cap" and bench.death_class(a) is None


def test_death_classes() -> None:
    def end(**kw: object) -> str:
        rec: dict[str, object] = {"ev": "end", "turn": 9, "how": "died",
                                  "killer": "killed by a jackal"}
        rec.update(kw)
        return json.dumps(rec)

    cases = {
        end(how="starved", killer="died of starvation"): "helpless_hunger",
        end(helpless="fainted from lack of food"): "helpless_hunger",
        end(helpless="frozen by a floating eye's gaze"): "helpless_frozen",
        end(repeat=12): "busy",
        end(occupation="searching"): "busy",
        end(): "fight",
        end(how="poisoned", killer="poisoned by a killer bee"): "other",
        end(how="quit", killer=None): None,
    }
    for line, want in cases.items():
        (lf,) = bench.read_lines([json.dumps({"ev": "start", "turn": 1}), line])
        assert bench.death_class(lf) == want, line


def test_restore_continues_one_life() -> None:
    lives = bench.read_lines(_lines(
        {"life": "r", "ev": "start", "turn": 1, "turn_cap": 100},
        _level("r", 1, 1), _level("r", 2, 20),
        {"life": "r", "ev": "saving", "turn": 30, "maxdepth": 2, "maxxl": 1},
        {"life": "r", "ev": "saved", "turn": 30},
        {"life": "x", "ev": "start", "turn": 1},
        {"life": "r", "ev": "restore", "turn": 30, "turn_cap": 100,
         "maxdepth": 2, "maxxl": 1, "achievements": []},
        _level("r", 3, 60),
    ))
    r, x = lives
    assert r.life == "r" and x.life == "x"
    assert r.restores == 1 and r.status == "unfinished"
    assert bench.max_depth(r) == 3 and r.turn_cap == 100
    summary = bench.summarize(lives)
    assert summary["lives"] == 2 and summary["by_position"][2] == 0.0
    assert summary["turn_caps"] == [0, 100]
    assert bench.BENCH_TURN_CAP == 5000


def test_saved_lives_are_not_scored() -> None:
    lives = bench.read_lines(_lines(
        {"life": "s", "ev": "start", "turn": 1},
        {"life": "s", "ev": "saved", "turn": 9},
    ))
    s = bench.summarize(lives)
    assert lives[0].status == "saved" and s["lives"] == 0
    assert s["still_saved"] == 1


def test_unlabelled_lines_split_at_start() -> None:
    lives = bench.read_lines(_lines(
        {"ev": "start", "turn": 1}, _level("", 2, 5),
        {"ev": "start", "turn": 1},
    ) + ["not json", ""])
    assert len(lives) == 2 and bench.max_depth(lives[0]) == 2


def test_bootstrap_interval() -> None:
    m = bench.bootstrap([0.0, 0.1, 0.2, 0.3])
    assert m.mean == pytest.approx(0.15) and m.low <= m.mean <= m.high
    assert bench.bootstrap([]).n == 0


def test_check_turn_cap() -> None:
    assert check_turn_cap(1) == 1
    for bad in (0, -1, 2 ** 64, True):
        with pytest.raises(ValueError):
            check_turn_cap(bad)


# ---- the engine's log, in live games --------------------------------------

def _records(path: Path) -> list[dict[str, object]]:
    return [json.loads(x) for x in path.read_text().splitlines()]


@live
def test_turn_cap_ends_the_life_alive(tmp_path: Path) -> None:
    log = tmp_path / "eval.jsonl"
    g = Game.launch(seed=42, turn_cap=30, eval_out=log)
    try:
        _create(g, "Valkyrie")
        for _ in range(20):
            if not g.at_command:
                break
            g.count("s", 5)
        assert isinstance(g.need, AckNeed)
        assert "Turn limit reached" in g.text()
        g.ack()
        assert g.closed
        assert g.ending[0].startswith("Turn limit reached")
    finally:
        g.close()
    recs = _records(log)
    assert {r["life"] for r in recs} == {g.character}
    assert recs[0]["ev"] == "start" and recs[0]["seed"] == 42
    assert recs[0]["turn_cap"] == 30 and recs[0]["role"] == "Valkyrie"
    end = recs[-1]
    assert end["ev"] == "end" and end["how"] == "cap" and end["turn"] == 30
    (life,) = bench.read_log(log)
    assert life.status == "cap" and life.turns == 30


@live
def test_a_death_is_recorded_before_the_questions(tmp_path: Path) -> None:
    """Seed 42: an Archeologist digging down dies on Dlvl 3 at turn 71."""
    log = tmp_path / "eval.jsonl"
    g = Game.launch(seed=42, eval_out=log)
    try:
        _create(g, "Archeologist")
        g.count("s", 2)
        for _ in range(200):
            if g.closed or isinstance(g.need, YnNeed) and not g.at_command \
                    and "possessions" in (g.need.prompt or ""):
                break
            if g.at_command and any("too hard to dig" in m.text
                                    for m in g.log.last(2)):
                for k in "jhlkyubn":
                    g.press(k)
                    if g.last is not None and g.last.moved:
                        break
                    if not g.at_command:
                        g.cancel()
                continue
            if g.at_command:
                g.press("a")
                if isinstance(g.need, YnNeed):
                    g.press("e")
                if isinstance(g.need, KeyNeed) and g.need.kind == "direction":
                    g.press(">")
            elif isinstance(g.need, YnNeed):
                break
            elif not settle(g).ok:
                g.cancel()
        # the questions are still open: the record must already be there
        assert not g.closed
    finally:
        g.close()
    recs = _records(log)
    end = recs[-1]
    assert end["ev"] == "end" and end["how"] == "died"
    assert end["turn"] == 71 and end["depth"] == 3
    assert end["killer"] == "killed by a wand"
    assert [r["depth"] for r in recs if r["ev"] == "level"] == [1, 2, 3]
    assert any(r["ev"] == "ach" and r["name"] == "shop" for r in recs)
    (life,) = bench.read_log(log)
    assert bench.balrog(life) == pytest.approx(value("Dlvl:3"))


@live
def test_save_and_restore_keep_the_label_and_cap(tmp_path: Path) -> None:
    log = tmp_path / "eval.jsonl"
    save = tmp_path / "save"
    g = Game.launch(seed=7, turn_cap=40, eval_out=log, save_out=save)
    first = g.character
    try:
        _create(g, "Valkyrie")
        g.count("s", 10)
        g.press("S")
        if isinstance(g.need, YnNeed):
            g.press("y")
        if not g.closed:
            settle(g)
    finally:
        g.close()
    restore = tmp_path / "restoring"
    shutil.move(str(save), restore)
    g = Game.launch(restore_in=restore, eval_out=log)
    try:
        settle(g)
        for _ in range(20):
            if not g.at_command:
                break
            g.count("s", 5)
        assert "Turn limit reached" in g.text()
        g.ack()
    finally:
        g.close()
    recs = _records(log)
    assert {r["life"] for r in recs} == {first}
    kinds = [r["ev"] for r in recs]
    assert kinds.index("saved") < kinds.index("restore")
    assert recs[kinds.index("restore")]["turn_cap"] == 40
    assert recs[-1]["how"] == "cap" and recs[-1]["turn"] == 40


@live
def test_no_log_unless_asked(tmp_path: Path) -> None:
    g = Game.launch(seed=42, turn_cap=5)
    try:
        _create(g, "Valkyrie")
        g.count("s", 10)
        assert "Turn limit reached" in g.text()
    finally:
        g.close()
    assert not list(tmp_path.iterdir())
