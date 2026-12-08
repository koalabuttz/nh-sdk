"""Tests for the outcome record, the message log and the helper tier.

The live tests need `nhsdk build` and skip without it.
"""

from __future__ import annotations

from typing import Iterator

import pytest

from nhsdk import (
    finish,
    AckNeed, ChoiceError, Fact, Game, GameOver, KeyNeed, MenuNeed, MessageLog,
    RunawayLoop, YnNeed, here, inventory, look, settle, travel, travel_to,
)
from nhsdk.record import death_lines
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
    # a free look is in the log, tagged, but left out of since/last
    said = [m for m in g.log.since(cur, free=True)]
    assert any("staircase up" in m.text for m in said)
    assert all(m.source == "look" for m in said)
    assert g.log.since(cur) == [] and not g.last.messages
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
def test_travel_reaches_a_square() -> None:
    # Seeded: unseeded, the farthest '.' was sometimes floor seen through a
    # doorway with no known way to it, and travel rightly made no progress.
    g = _valkyrie(seed=101)
    try:
        _travel_far(g)
    finally:
        g.close()


def _travel_far(g: Game) -> None:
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
        if r.reason not in ("stopped", "blocked"):   # a pet swaps next time
            break
    assert r.reason == "arrived", str(r)
    assert g.obs.hero == target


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
        g.select("3")
    g.cancel()
    assert g.at_command
    assert travel(g, 1, 1).reason in ("no_progress", "stopped", "arrived",
                                      "prompt", "door", "blocked")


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
    g.press("y")
    assert g.dying and not g.closed
    with pytest.raises(GameOver, match=r"finish\(game\)"):
        g.press("n")
    r = finish(g)
    assert r.reason == "closed" and r.ok and "You quit in" in r.text
    assert g.ending and g.ending[0].endswith("Agent the Valkyrie...")
    assert any(e.startswith("You quit in The Dungeons of Doom") for e in g.ending)
    assert [m.text for m in g.log.last(len(g.ending))] == list(g.ending)
    with pytest.raises(GameOver, match="You quit in"):
        g.press("s")



def test_death_lines_drop_questions() -> None:
    said = ["The jackal bites!", "You die...",
            "Do you want your possessions identified? [ynq] (n)", ""]
    assert death_lines(said) == ["The jackal bites!", "You die..."]
    assert death_lines(["x%d" % i for i in range(20)], keep=3) == [
        "x17", "x18", "x19"]


@live
def test_terrain_under_the_hero_and_doors() -> None:
    # Seed 101: the hero starts on the up staircase in a room with three
    # empty doorways, drawn '.' like the floor.
    g = _valkyrie(seed=101)
    try:
        o = g.obs
        hero = o.hero
        assert hero is not None
        assert o.under_hero == "<" and o.terrain(*hero).char == "<"
        assert o.find("<") == [] and o.find("<", terrain=True) == [hero]
        assert "Under the hero: <" in g.screen()
        doors = o.where(Fact.DOOR)
        assert doors and all(o.cell(*p).char == "." for p in doors)
        assert not o.fact(*hero) & Fact.DOOR
    finally:
        g.close()


@live
def test_travel_says_a_door_stopped_it() -> None:
    # Seed 104: a closed door three squares east of the start.  Travel never
    # opens doors (the game skips autoopen while travelling); stepping into
    # the door with its direction key does.
    g = _valkyrie(seed=104)
    try:
        door = [p for p in g.obs.where(Fact.DOOR) if g.obs.cell(*p).char == "+"]
        assert door
        r = travel(g, *door[0])
        assert r.reason == "door" and not r.ok, str(r)
        assert r.blocker == door[0]
        assert any("door is closed" in m.text for m in r.outcome.messages)
        hero = g.obs.hero
        assert hero is not None
        dx, dy = door[0][0] - hero[0], door[0][1] - hero[1]
        key = {(1, 0): "l", (-1, 0): "h", (0, 1): "j", (0, -1): "k"}[(dx, dy)]
        for _ in range(5):          # "This door is locked" never comes here
            g.press(key)
            if g.obs.cell(*door[0]).char != "+":
                break
        assert g.obs.fact(*door[0]) & Fact.DOOR
    finally:
        g.close()


@live
def test_inventory_reads_and_closes(valk: Game) -> None:
    g = valk
    r = inventory(g)
    assert r.ok and g.at_command and r.outcome.took_time is False
    letters = {x.letter: x.text for x in r.rows}
    assert "spear (weapon in" in letters["a"]   # right or left hand
    assert "food ration" in letters["d"]      # one, or two in 1 game of 6
    assert "Comestibles" in r.text and "d - " in r.text


@live
def test_screen_shows_an_open_menu(valk: Game) -> None:
    g = valk
    g.press("^O")
    assert isinstance(g.need, MenuNeed)
    assert "The Dungeons of Doom" in g.screen()
    g.cancel()
    assert g.at_command


@live
def test_travel_prompt_stays_out_of_the_log(valk: Game) -> None:
    g = valk
    cur = g.log.cursor
    r = travel_to(g, "<")
    hero = g.obs.hero
    assert hero is not None
    floor = [p for p in g.obs.find(".") if abs(p[0] - hero[0]) <= 3
             and p[1] == hero[1]]
    r = travel(g, *floor[0])
    texts = [m.text for m in g.log.since(cur)]
    assert not any("travel to" in t or "For instructions" in t for t in texts)
    free = [m for m in g.log.since(cur, free=True) if m.source == "prompt"]
    assert any("travel to" in m.text for m in free)
    assert r.outcome.messages == () or all(not m.free
                                           for m in r.outcome.messages)


@live
def test_ending_without_a_tombstone() -> None:
    # Seed 42: an Archeologist who digs down dies at T:43.  Escaping every
    # death question skips the tombstone; the cause is the last messages.
    from test_seed import _create
    g = Game.launch(seed=42)
    try:
        _create(g, "Archeologist")
        g.count("s", 2)
        for _ in range(80):
            if g.need is None:
                break
            if isinstance(g.need, YnNeed) and "Do you want" in g.need.prompt:
                g._finishing = True     # escaping is what this test is about
                g.cancel()
                continue
            if g._finishing and isinstance(g.need, AckNeed):
                g.ack()
                continue
            if not g.at_command and not settle(g).ok:
                continue
            if any("too hard to dig" in m.text for m in g.log.last(3)):
                for k in "jhlkyubn":
                    if not g.at_command:
                        g.cancel()
                    g.press(k)
                    if g.last is not None and g.last.moved:
                        break
            if not g.at_command:
                continue
            g.press("a")
            if isinstance(g.need, YnNeed):
                g.press("e")
            if isinstance(g.need, KeyNeed) and g.need.kind == "direction":
                g.press(">")
            elif not g.at_command:
                g.cancel()
        assert g.closed
        assert "You die..." in g.ending
        assert not any(t.startswith("Tombstone:") for t in g.ending)
    finally:
        g.close()
