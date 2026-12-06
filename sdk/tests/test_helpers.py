"""Tests for the outcome record, the message log and the helper tier.

The live tests need `nhsdk build` and skip without it.
"""

from __future__ import annotations

from typing import Iterator

import pytest

from nhsdk import (
    AckNeed, ChoiceError, Fact, Game, GameOver, KeyNeed, MenuNeed, MessageLog,
    RunawayLoop, YnNeed, here, look, settle, travel, travel_to,
)
from nhsdk.paths import layout
from nhsdk.record import ending_lines
from nhsdk.wire import offered_letters

TOMBSTONE = """
                       ----------
                      /          \\
                     /    REST    \\
                    /      IN      \\
                   /     PEACE      \\
                  /                  \\
                  |      Agent       |
                  |       0 Au       |
                  |    killed by     |
                  |  falling down a  |
                  |    mine shaft    |
                  |                  |
                  |       2026       |
                 *|     *  *  *      | *
        _________)/\\\\_//(\\/(/\\)/\\//\\/|_)_______


Goodbye Agent the Archeologist...

You died in The Dungeons of Doom on dungeon level 2 with 50 points,
and 0 pieces of gold, after 43 moves.
You were level 1 with a maximum of 13 hit points when you died.
"""


def test_ending_lines() -> None:
    assert ending_lines(["", TOMBSTONE]) == [
        "Tombstone: Agent, 0 Au, killed by falling down a mine shaft",
        "Goodbye Agent the Archeologist...",
        "You died in The Dungeons of Doom on dungeon level 2 with 50 points,"
        " and 0 pieces of gold, after 43 moves.",
        "You were level 1 with a maximum of 13 hit points when you died.",
    ]
    assert ending_lines(["Farvel Agent the Valkyrie...\n\nYou quit."]) == [
        "Farvel Agent the Valkyrie...", "You quit."]


def test_offered_letters() -> None:
    assert offered_letters("What do you want to eat? [de or ?*]") == "de"
    assert offered_letters("What do you want to wield? [- a-c or ?*]") == "-abc"
    assert offered_letters("What do you want to drop? [$a-cf or ?*]") == "$abcf"
    assert offered_letters("What do you want to read? [*]") == ""
    assert offered_letters("Call it:") is None


def test_message_log_cursor() -> None:
    log = MessageLog(keep=3)
    for i in range(5):
        log.add("m%d" % i, 7)
    assert log.cursor == 5 and len(log) == 3
    assert [m.text for m in log.since(3)] == ["m3", "m4"]
    assert [m.n for m in log.last(2)] == [3, 4]
    assert all(m.turn == 7 for m in log)


live = pytest.mark.skipif(not (layout().is_built() and layout().is_staged()),
                          reason="needs `nhsdk build`")


def _valkyrie(seed: int | None = None) -> Game:
    g = Game.launch(seed=seed)
    g.press("n")
    while not g.at_command:
        need = g.need
        if isinstance(need, AckNeed):
            g.ack()
        elif isinstance(need, YnNeed):
            g.press("y")
        elif isinstance(need, MenuNeed):
            rows = " / ".join(r.text for r in g.menu_rows() if r.selectable)
            for want in ("Valkyrie", "No, just start play", "Yes; start game",
                         "human", "female", "lawful"):
                if want in rows:
                    g.select(want)
                    break
            else:
                raise AssertionError("unexpected menu: " + rows)
        else:
            raise AssertionError("unexpected request %r" % (need,))
    return g


@pytest.fixture
def valk() -> Iterator[Game]:
    g = _valkyrie()
    yield g
    g.close()


@live
def test_outcome_and_log(valk: Game) -> None:
    g = valk
    g.press("i")
    g.cancel()
    assert g.last is not None and g.last.took_time is False
    assert g.last.quiet and not g.last.moved
    cur = g.log.cursor
    g.press(":")
    assert g.last is not None and g.last.took_time is False
    said = [m.text for m in g.log.since(cur)]
    assert any("staircase up" in t for t in said)
    assert g.last.messages and g.last.messages[0].n == cur
    m = g.mark()
    g.count("s", 3)
    out = g.since(m)
    assert out.took_time is True and (out.turns or 0) >= 1


@live
def test_here_look_and_travel_to(valk: Game) -> None:
    g = valk
    r = here(g)
    assert r.ok and "staircase up" in r.text
    pets = g.obs.where(Fact.PET)
    assert pets
    r = look(g, *pets[0])
    assert r.ok and "tame" in r.text and "Pick a" not in r.text
    assert r.outcome.took_time is False
    r = travel_to(g, "<")  # the hero starts on the up staircase
    assert r.ok and r.reason == "arrived" and r.target == g.obs.hero
    r = travel_to(g, ">")
    assert r.reason in ("not_found", "arrived", "stopped")
    if r.reason == "not_found":
        assert g.at_command


@live
def test_travel_reaches_a_square(valk: Game) -> None:
    g = valk
    hero = g.obs.hero
    assert hero is not None
    floor = sorted(g.obs.find("."), key=lambda p: -abs(p[0] - hero[0]) - abs(p[1] - hero[1]))
    target = floor[0]
    for _ in range(6):
        r = travel(g, *target)
        if r.reason == "prompt":
            assert settle(g).reason in ("done", "prompt")
            if not g.at_command:
                pytest.skip("travel ended at a question: %r" % (g.need,))
            continue
        if r.reason != "stopped":
            break
    assert r.reason == "arrived", str(r)
    assert g.obs.hero == target and r.outcome.moved


@live
def test_travel_to_an_unreachable_square_ends() -> None:
    # Seed 101: the corner (1, 1) is rock the game knows no way to.  The
    # first travel walks toward it; after that the hero stands still while
    # a turn passes, which is no_progress, not stopped.
    g = _valkyrie(seed=101)
    try:
        reasons = []
        for _ in range(10):
            r = travel(g, 1, 1)
            reasons.append(r.reason)
            if r.reason != "stopped":
                break
        assert reasons[-1] == "no_progress", reasons
        assert not r.outcome.moved and r.outcome.took_time is True
    finally:
        g.close()


@live
def test_settle_stops_at_questions(valk: Game) -> None:
    g = valk
    assert settle(g).reason == "done"
    g.press("e")
    need = g.need
    assert isinstance(need, YnNeed) and need.letters
    r = settle(g)
    assert not r.ok and r.reason == "prompt" and r.need == need
    with pytest.raises(ChoiceError):
        g.select("food ration")  # item prompts take letters
    with pytest.raises(ChoiceError):
        g.select("Z")
    g.cancel()
    assert g.at_command
    assert travel(g, 1, 1).reason in ("no_progress", "stopped", "arrived",
                                      "prompt")


@live
def test_runaway_cap() -> None:
    g = _valkyrie()
    g.max_idle = 6  # character creation alone is a dozen free actions
    try:
        with pytest.raises(RunawayLoop):
            for _ in range(10):
                g.press("i")
                g.cancel()
        with pytest.raises(RunawayLoop):
            g.press("s")  # parked: every later action raises too
        assert isinstance(g.need, KeyNeed)
    finally:
        g.close()


@live
def test_ending_is_logged(valk: Game) -> None:
    g = valk
    g.press("#")
    g.type("quit")
    screens: list[str] = []
    while g.need is not None:
        if isinstance(g.need, YnNeed):
            g.press("y" if "quit" in g.need.prompt else "n")
        else:
            screens.append(g.screen())  # shows a waiting text window
            g.ack()
    assert any("--- text window ---" in x and "You quit in" in x
               for x in screens)
    assert g.ending and g.ending[0].endswith("Agent the Valkyrie...")
    assert any(e.startswith("You quit in The Dungeons of Doom") for e in g.ending)
    assert [m.text for m in g.log.last(len(g.ending))] == list(g.ending)
    with pytest.raises(GameOver, match="You quit in"):
        g.press("s")

