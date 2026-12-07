"""Tests for seed sets and benchmark mode.

The seed tests need no game.  The run tests play live games, so they need
`nhsdk build` and skip without it.
"""

from __future__ import annotations

import json
import shutil
import threading
import time
from collections.abc import Iterator
from pathlib import Path

import pytest

from nhsdk import Game, GameOver
from nhsdk import benchrun, seeds
from nhsdk.cli import main
from nhsdk.paths import layout
from nhsdk.session import runtime_dir, seed_file

live = pytest.mark.skipif(not (layout().is_built() and layout().is_staged()),
                          reason="needs `nhsdk build`")


# ---- seed sets ---------------------------------------------------------

def test_dev_set_is_fixed() -> None:
    dev = seeds.seed_set("dev")
    assert len(dev) == 20 and dev.groups == 4
    # Golden values: changing the derivation must change seeds.VERSION.
    assert dev.seeds[:2] == (3631737070602468041, 6936503944315237150)
    assert dev.group(1) == dev.seeds[5:10]
    assert dev.key_fingerprint == seeds.fingerprint(b"public")
    assert all(0 <= s < 2 ** 63 for s in dev.seeds)
    assert len(set(dev.seeds)) == 20


def test_sets_differ_by_key_and_name() -> None:
    a = seeds.seed_set("heldout", b"k1")
    b = seeds.seed_set("heldout", b"k2")
    assert len(a) == 30 and a.groups == 6
    assert set(a.seeds).isdisjoint(b.seeds)
    assert seeds.derive(b"k1", "dev", 0) != seeds.derive(b"k1", "heldout", 0)
    with pytest.raises(LookupError):
        seeds.seed_set("heldout")
    with pytest.raises(ValueError):
        seeds.seed_set("dev").group(4)
    assert seeds.seed_set("calibration").seeds == tuple(range(101, 121))


def test_read_key(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(seeds.KEY_ENV, raising=False)
    monkeypatch.delenv(seeds.KEY_FILE_ENV, raising=False)
    with pytest.raises(LookupError):
        seeds.read_key()
    monkeypatch.setenv(seeds.KEY_ENV, "from-env")
    assert seeds.read_key() == b"from-env"
    f = tmp_path / "key"
    f.write_text("from-file\n")
    assert seeds.read_key(f) == b"from-file"
    f.write_text("public")
    with pytest.raises(ValueError):
        seeds.read_key(f)


def test_heldout_seeds_print_only_when_asked(
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setenv(seeds.KEY_ENV, "secret")
    secret = seeds.seed_set("heldout", b"secret").seeds[0]
    assert main(["bench", "seeds", "heldout"]) == 0
    assert str(secret) not in capsys.readouterr().out
    assert main(["bench", "seeds", "heldout", "--show", "--group", "0"]) == 0
    assert str(secret) in capsys.readouterr().out


def test_seeds_file(tmp_path: Path) -> None:
    f = tmp_path / "s"
    f.write_text("# group 0\n101\n\n102  # second\n")
    assert benchrun.read_seeds_file(f) == (101, 102)


# ---- the run -----------------------------------------------------------

BOT = "ztestbench"


def _attach(bot: str, timeout: float = 30) -> Game:
    end = time.time() + timeout
    while True:
        try:
            g = Game.connect(bot)
            if not g.closed:
                return g
            g.close()
        except (ConnectionError, GameOver):
            pass
        if time.time() > end:
            raise TimeoutError("no life to attach to")
        time.sleep(0.2)


def _play_out(g: Game) -> None:
    """Search until the turn cap ends the life."""
    try:
        while not g.closed:
            if g.at_command:
                g.count("s", 5)
            else:
                g.ack()
    except GameOver:
        pass
    finally:
        g.close()


@pytest.fixture
def fresh(tmp_path: Path) -> Iterator[Path]:
    lay = layout()
    shutil.rmtree(runtime_dir(lay, BOT), ignore_errors=True)
    yield tmp_path / "private"
    shutil.rmtree(runtime_dir(lay, BOT), ignore_errors=True)


@live
def test_run_hides_the_seed_and_plays_each_seed_once(fresh: Path) -> None:
    lay = layout()
    spec = benchrun.RunSpec((101, 102), name="test", turn_cap=20)
    result: list[int] = []
    t = threading.Thread(target=lambda: result.append(
        benchrun.run(BOT, spec, fresh, gap=0.2, log=open("/dev/null", "w"))))
    t.start()
    try:
        characters = []
        for life in (1, 2):
            g = _attach(BOT)
            assert g.seed is None
            assert not seed_file(lay, BOT).exists()
            assert g.obs.stats.title is not None \
                and "Stripling" in g.obs.stats.title
            m = benchrun.read_marker(lay, BOT)
            assert m is not None and m["life"] == life and m["lives"] == 2
            characters.append(g.character)
            _play_out(g)
        assert characters[0] != characters[1]
    finally:
        t.join(timeout=60)
    assert result == [0]
    m = benchrun.read_marker(lay, BOT)
    assert m is not None and m["state"] == "over"
    # start and stop are refused while the bot is in a run
    assert main(["start", BOT]) == 2
    assert main(["stop", BOT]) == 2
    v = benchrun.verify(fresh)
    assert v.ok and v.played == 2 and not v.unplayed, v.problems
    assert [lf.seed for lf in v.lives] == [101, 102]
    assert all(lf.status == "cap" and lf.role == "Valkyrie" for lf in v.lives)
    # the private folder is the run's alone, and never reused
    assert (fresh.stat().st_mode & 0o777) == 0o700
    with pytest.raises(FileExistsError):
        benchrun.run(BOT, spec, fresh)
    # a manifest that disagrees with the log fails verification
    man = json.loads((fresh / "run.json").read_text())
    man["lives"][1]["seed"] = 999
    (fresh / "run.json").write_text(json.dumps(man))
    v = benchrun.verify(fresh)
    assert not v.ok and "another seed" in v.problems[0]


@live
def test_a_save_is_restored_in_place(fresh: Path) -> None:
    spec = benchrun.RunSpec((101,), name="test", turn_cap=30)
    t = threading.Thread(target=lambda: benchrun.run(
        BOT, spec, fresh, gap=0.2, log=open("/dev/null", "w")))
    t.start()
    try:
        g = _attach(BOT)
        who = g.character
        g.count("s", 5)
        before = g.obs.stats.time
        g.press("S")
        while not g.closed:
            g.press("y") if g.need is not None and g.need.kind == "yn" \
                else g.ack()
        g.close()
        g = _attach(BOT)
        assert g.character == who and g.obs.stats.time == before
        assert g.seed is None
        _play_out(g)
    finally:
        t.join(timeout=60)
    v = benchrun.verify(fresh)
    assert v.ok and v.lives[0].restores == 1 and v.lives[0].status == "cap"
