"""Tests for seeded, reproducible games.

All of them play live games, so they need `nhsdk build` and skip without it.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from nhsdk import AckNeed, Game, KeyNeed, MenuNeed, YnNeed, settle
from nhsdk.paths import layout
from nhsdk.transport import check_seed

live = pytest.mark.skipif(not (layout().is_built() and layout().is_staged()),
                          reason="needs `nhsdk build`")

WALK = "hhhhjjjjllllkkkkss" * 3
TERRAIN = set("-|.#<>{}_")  # doors ('+') change as monsters open them


def _create(g: Game, role: str) -> None:
    g.press("n")
    while not g.at_command:
        need = g.need
        if isinstance(need, AckNeed):
            g.ack()
        elif isinstance(need, YnNeed):
            g.press("y")
        elif isinstance(need, MenuNeed):
            rows = " / ".join(r.text for r in g.menu_rows() if r.selectable)
            for want in (role, "No, just start play", "Yes; start game",
                         "human", "female", "lawful"):
                if want in rows:
                    g.select(want)
                    break
            else:
                raise AssertionError("unexpected menu: " + rows)
        else:
            raise AssertionError("unexpected request %r" % (need,))


def _walk(g: Game, keys: str) -> list[str]:
    seen = [json.dumps(g.obs.raw, sort_keys=True)]
    for k in keys:
        if not g.at_command:
            break
        g.press(k)
        seen.append(json.dumps(g.obs.raw, sort_keys=True))
    return seen


def _play(seed: int) -> list[str]:
    g = Game.launch(seed=seed)
    try:
        _create(g, "Valkyrie")
        return _walk(g, WALK)
    finally:
        g.close()


def test_check_seed() -> None:
    assert check_seed(0) == 0 and check_seed(2 ** 64 - 1) == 2 ** 64 - 1
    for bad in (-1, 2 ** 64, True):
        with pytest.raises(ValueError):
            check_seed(bad)


@live
def test_same_seed_same_game() -> None:
    a, b, c = _play(42), _play(42), _play(43)
    assert len(a) == len(WALK) + 1
    assert a == b                 # every snapshot, byte for byte
    assert a[0] != c[0]           # another seed, another game


@live
def test_seed_survives_save_and_restore(tmp_path: Path) -> None:
    def once(root: Path) -> list[str]:
        g = Game.launch(seed=42, save_out=root / "save")
        _create(g, "Valkyrie")
        _walk(g, "hhjjllkkss")
        g.press("S")
        if isinstance(g.need, YnNeed):
            g.press("y")
        g.close()
        meta = (root / "save" / "provenance.txt").read_text().splitlines()
        assert "seed=42" in meta
        # no seed given: the launcher takes it from the save
        g = Game.launch(restore_in=root / "save", save_out=root / "again")
        try:
            return _walk(g, WALK)
        finally:
            g.close()

    a = once(tmp_path / "a")
    b = once(tmp_path / "b")
    assert len(a) > 10 and a == b

    # a different seed cannot be forced onto a seeded save
    root = tmp_path / "c"
    g = Game.launch(seed=42, save_out=root / "save")
    _create(g, "Valkyrie")
    g.press("S")
    if isinstance(g.need, YnNeed):
        g.press("y")
    g.close()
    g = Game.launch(restore_in=root / "save", seed=43)
    assert g.closed and g.need is None
    g.close()


def _dig_maps(seed: int, waits: int, goal: int = 5) -> dict[int, dict[tuple[int, int], str]]:
    """An Archeologist searches ``waits`` turns, then digs down level by level.

    Returns the terrain seen on each level.  Digging lands the hero on a
    random square, so two runs see different parts of a level.
    """
    maps: dict[int, dict[tuple[int, int], str]] = {}
    g = Game.launch(seed=seed)
    try:
        _create(g, "Archeologist")
        g.count("s", waits)
        for _ in range(80):
            if not g.at_command and not settle(g).ok:
                break                       # died, or a question
            depth = g.obs.stats.depth or 0
            seen = maps.setdefault(depth, {})
            for y, row in enumerate(g.obs.rows()):
                for x, ch in enumerate(row):
                    if ch in TERRAIN:
                        seen[(x, y)] = ch
            if depth >= goal:
                break
            if any("too hard to dig" in m.text for m in g.log.last(3)):
                for k in "jhlkyubn":       # off the stairs
                    if not g.at_command:
                        g.cancel()
                    g.press(k)
                    if g.last is not None and g.last.moved:
                        break
            if not g.at_command:
                continue
            g.press("a")
            if isinstance(g.need, YnNeed):
                g.press("e")                # the Archeologist's pick-axe
            if isinstance(g.need, KeyNeed) and g.need.kind == "direction":
                g.press(">")
            elif not g.at_command:
                g.cancel()
    finally:
        g.close()
    return maps


@live
def test_levels_do_not_depend_on_history() -> None:
    """A level is built from its own seed, whenever the hero gets there."""
    deep_overlap = 0
    for seed in (11, 14):
        a = _dig_maps(seed, waits=2)
        b = _dig_maps(seed, waits=12)
        for depth in set(a) & set(b):
            both = set(a[depth]) & set(b[depth])
            differ = [p for p in both if a[depth][p] != b[depth][p]]
            assert not differ, (seed, depth, differ)
            if depth >= 2:
                deep_overlap += len(both)
    assert deep_overlap >= 100        # the check compared real map


@live
def test_abandon_ends_a_seeded_session() -> None:
    from nhsdk.cli import _alive, main
    from nhsdk.session import pid_file

    lay = layout()
    bot = "seedstoptest"
    try:
        assert main(["start", bot, "--seed", "5"]) == 0
        assert _alive(lay, bot) and pid_file(lay, bot).is_file()
        assert main(["stop", bot, "--abandon"]) == 0
        assert not _alive(lay, bot)
        assert not pid_file(lay, bot).exists()
    finally:
        if _alive(lay, bot):
            main(["stop", bot, "--abandon"])


@live
def test_character_id_follows_the_character() -> None:
    from nhsdk.cli import _alive, main

    lay = layout()
    bot = "charidtest"

    def ident() -> tuple[str | None, int | None]:
        with Game.connect(bot, lay=lay) as g:
            if not g.at_command:
                _create(g, "Valkyrie")
            return g.character, g.seed

    try:
        assert main(["start", bot]) == 0            # unseeded
        first, seed = ident()
        assert first and seed is None
        assert main(["stop", bot]) == 0             # save ...
        assert main(["start", bot]) == 0            # ... and restore
        assert ident() == (first, None)
        assert main(["stop", bot, "--abandon"]) == 0
        assert main(["start", bot, "--seed", "9"]) == 0
        second, seed = ident()
        assert second and second != first and seed == 9
    finally:
        if _alive(lay, bot):
            main(["stop", bot, "--abandon"])
        shutil.rmtree(lay.state / "bots" / bot, ignore_errors=True)
