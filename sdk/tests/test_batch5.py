"""Playtest-five backlog: overview, shop, conditions, trap reason, ending."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from nhsdk import (
    Game, GameOver, InvalidAction, KeyNeed, finish, overview, settle, travel,
    travel_to,
)
from nhsdk.helpers import _trap_in_the_way
from nhsdk.overview import parse_overview
from nhsdk.paths import layout
from nhsdk.shop import ShopTracker, parse_bill, parse_entry
from nhsdk.wire import Fact, parse_obs
from test_sdk import OBS

live = pytest.mark.skipif(not (layout().is_built() and layout().is_staged()),
                          reason="needs `nhsdk build`")


# ---------------------------------------------------------------- conditions


def test_conditions_accept_names() -> None:
    cond = [{"text": "Blind", "color": "none", "style": 0},
            {"text": "Stun", "color": "none", "style": 0}]
    o = parse_obs(dict(OBS, cond=cond))
    assert "Blind" in o.conditions and "blind" in o.conditions
    assert "Conf" not in o.conditions
    assert o.has_condition("stun") and not o.has_condition("Hallu")
    assert o.conditions.names == ("Blind", "Stun")
    assert o.conditions[0] in o.conditions            # still a tuple of values


# ---------------------------------------------------------------- overview

OVERVIEW = """\
The Dungeons of Doom: levels 1 to 4
   Level 1:
      A fountain.
   Level 2:
      Stairs down to The Gnomish Mines.
   Level 4: <- You are here.
      Some shops.
The Gnomish Mines: levels 3 to 3
   Level 3:
      A shop, a temple to Tyr.
"""


def test_overview_keeps_branch_stairs_apart_from_the_branch() -> None:
    ov = parse_overview(OVERVIEW.splitlines())
    assert [s.name for s in ov.sections] == ["The Dungeons of Doom",
                                             "The Gnomish Mines"]
    assert ov.branch == "The Dungeons of Doom" and not ov.in_mines
    sect, here = ov.here  # type: ignore[misc]
    assert here.depth == 4 and sect.first == 1 and sect.last == 4
    stairs = ov.branch_stairs("mines")
    assert [(d, b.kind, b.to) for d, b in stairs] == [
        (2, "Stairs down", "The Gnomish Mines")]
    assert ov.sections[0].levels[1].notes == ()


def test_overview_in_the_mines() -> None:
    text = OVERVIEW.replace("Level 4: <- You are here.", "Level 4:").replace(
        "   Level 3:\n      A shop", "   Level 3: <- You are here.\n      A shop")
    ov = parse_overview(text.splitlines())
    assert ov.in_mines and ov.here is not None and ov.here[1].depth == 3


# ---------------------------------------------------------------- shop


def test_shop_entry_and_bill_text() -> None:
    assert parse_entry('"Hello, Agent!  Welcome to Droichead Atha\'s '
                       'second-hand bookstore!"') == (
        "Droichead Atha", "second-hand bookstore", False)
    assert parse_entry('"Salutations, Agent!  Welcome again to Kostas\' '
                       'general store!"') == ("Kostas", "general store", True)
    assert parse_entry("You enter Kostas's delicatessen!") == (
        "Kostas", "delicatessen", False)
    assert parse_entry("You see here a dagger.") is None
    items, total = parse_bill([
        "Unpaid items:",
        "d - a +0 dagger (unpaid)                       4 zorkmids",
        "e - 2 apples (unpaid)                          14 zorkmids",
        "",
        "* - Total:                                     18 zorkmids"])
    assert [(i.letter, i.cost) for i in items] == [("d", 4), ("e", 14)]
    assert total == 18


def test_shop_tracker_follows_entry_fees_and_exit() -> None:
    t = ShopTracker()
    t.update([], (5, 5), 2, [])                     # outside, one step west
    shop, _ = t.update(["Hello, Agent!  Welcome to Kostas's general store!"],
                       (6, 5), 2,
                       ["Hello, Agent!  Welcome to Kostas's general store!"])
    assert shop is not None and shop.name == "Kostas's general store"
    shop, stale = t.update(["Usage fee, 5 zorkmids."], (7, 5), 2,
                           ["Usage fee, 5 zorkmids."])
    assert shop is not None and shop.fees == 5 and stale and not shop.bill_known
    t.set_bill(parse_bill(["d - a dagger    4 zorkmids"])[0], 4)
    assert t.shop is not None and t.shop.owes == 9 and t.shop.bill_known
    shop, _ = t.update([], (5, 5), 2, [])           # back on the street side
    assert shop is None
    t.update(["Hello, Agent!  Welcome to Kostas's general store!"], (6, 5), 2,
             ["Hello, Agent!  Welcome to Kostas's general store!"])
    assert t.update([], (6, 5), 3, [])[0] is None   # another level


# ---------------------------------------------------------------- trap reason


def _map_obs(rows: list[str], hero: tuple[int, int]):  # type: ignore[no-untyped-def]
    pal = [[0, " ", "none", 0, "none"]]
    ids: dict[str, int] = {" ": 0}
    cells = []
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != " ":
                if ch not in ids:
                    ids[ch] = len(pal)
                    pal.append([ids[ch], ch, "none", 0, "none"])
                cells.append([x, y, ids[ch]])
    rec = dict(OBS, pal=pal, map=cells, cur=list(hero),
               flags=[[hero[0], hero[1], int(Fact.HERO)]])
    return parse_obs(rec)


def test_trap_is_named_when_it_is_the_only_way() -> None:
    corridor = ["-----", "|.^.|", "-----"]
    o = _map_obs(corridor, (1, 1))
    assert _trap_in_the_way(o, (3, 1)) == (2, 1)
    wide = ["-----", "|...|", "|.^.|", "|...|", "-----"]
    assert _trap_in_the_way(_map_obs(wide, (1, 2)), (3, 2)) is None
    assert _trap_in_the_way(_map_obs(corridor, (1, 1)), (1, 1)) is None


# ---------------------------------------------------------------- live


def _start(seed: int = 104) -> Game:
    g = Game.launch(seed=seed)
    g.press("n")
    while not g.at_command:
        from nhsdk import AckNeed, MenuNeed, YnNeed
        need = g.need
        if isinstance(need, AckNeed):
            g.ack()
        elif isinstance(need, YnNeed):
            g.press("y")
        elif isinstance(need, MenuNeed):
            for want in ("Valkyrie", "No, just start play", "Yes; start game",
                         "human", "female", "lawful"):
                try:
                    g.select(want)
                    break
                except Exception:
                    continue
            else:
                raise AssertionError("menu")
    return g


@live
def test_seed_104_door_prompt_and_travel_to_door() -> None:
    g = _start()
    try:
        assert isinstance(g.last.took_time, (bool, type(None)))   # never None
        # the game never matches doors in its feature search
        r = travel_to(g, "+")
        assert r.reason == "not_found"
        assert g.at_command
        r = travel(g, 40, 7)
        assert r.reason == "door"
        shown = [m.text for m in g.obs.messages]
        assert not any("Where do you want to travel" in t for t in shown)
        assert "Where do you want to travel" not in g.screen()
        # ^O is parsed
        ov = overview(g)
        assert ov.ok and ov.overview is not None
        assert ov.overview.branch == "The Dungeons of Doom"
        assert g.hero == g.obs.hero and g.depth == 1 and g.hp == g.hp_max
        # a key sent at a question: the error names the question
        g.press("e")
        with pytest.raises(InvalidAction, match="waiting"):
            g.type("x")
        g.cancel()
        assert finish(g).reason == "alive"
    finally:
        g.close()


@live
def test_game_over_after_death_and_finish() -> None:
    g = _start(seed=42)
    try:
        g.press("#")
        g.type("quit")
        g.press("y")
        assert g.dying
        r = settle(g)
        assert r.reason == "dead"
        with pytest.raises(GameOver, match="finish"):
            g.press("s")
        r = finish(g)
        assert r.ok and r.reason == "closed" and r.text
        assert g.closed
    finally:
        g.close()


def test_lost_session_and_run_log(tmp_path: Path) -> None:
    from nhsdk import cli
    from nhsdk.paths import Layout
    lay = Layout(root=tmp_path)
    from nhsdk.session import pid_file, runtime_dir
    runtime_dir(lay, "b").mkdir(parents=True)
    assert not cli.lost_session(lay, "b")
    pid_file(lay, "b").write_text("999999\n")        # no such process
    assert cli.lost_session(lay, "b")
    log = cli.runs_log(lay, "b")
    log.write_text(json.dumps({
        "at": "t", "script": "s.py", "status": 0, "error": None, "seconds": 1,
        "actions": 5, "turn_before": 1, "turn_after": 9, "depth": 1, "hp": 5,
        "closed": False, "character": "c"}) + "\n")
    import argparse
    assert cli.cmd_runs(lay, argparse.Namespace(bot="b", last=5)) == 0
