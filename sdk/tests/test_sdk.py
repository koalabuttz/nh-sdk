"""NH-SDK tests. The live tests need `nhsdk build` and skip without it."""

from __future__ import annotations

import pytest

from nhsdk import (
    AckNeed, ChoiceError, Fact, Game, InvalidAction, KeyNeed, MenuNeed, MenuRow,
    YnNeed, key_byte, pick_row,
)
from nhsdk.paths import layout
from nhsdk.wire import ChunkAssembler, Stats, StatusValue, WireError, parse_obs

OBS = {
    "v": 1, "ch": "player", "type": "obs", "d": 3, "seq": 2, "base": None,
    "s": {"time": {"text": "7", "color": "none", "style": 0}},
    "cond": [], "pal": [[0, " ", "none", 0, "none"], [1, "@", "white", 0, "none"]],
    "map": [[5, 3, 1]], "cur": [5, 3],
    "msg": [{"e": 1, "text": "Hello.", "style": 0}], "hist": [], "windows": [],
    "need": {"id": 4, "kind": "command"},
}


def test_parse_obs() -> None:
    o = parse_obs(OBS)
    assert o.cell(5, 3).char == "@"
    assert o.find("@") == [(5, 3)]
    assert o.status_text("time") == "7"
    assert o.need == KeyNeed(4, "command")
    assert len(o.rows()) == 21 and len(o.rows()[0]) == 80
    assert o.fact(5, 3) == Fact(0)


def test_cell_is_bounds_checked() -> None:
    o = parse_obs(OBS)
    assert o.cell(0, 0).char == " " and o.cell(79, 20).char == " "
    for x, y in ((80, 3), (-1, 3), (5, 21), (5, -1)):
        with pytest.raises(IndexError, match="off the map"):
            o.cell(x, y)


def test_hero_falls_back_to_the_cursor() -> None:
    # Inside a vapor cloud the hero's square shows the cloud and no cell
    # carries the hero fact; the cursor sits on the hero at a command.
    cloud = dict(OBS, pal=[[0, " ", "none", 0, "none"], [1, "#", "gray", 0, "none"]])
    assert parse_obs(cloud).hero == (5, 3)
    direction = dict(cloud, need={"id": 4, "kind": "direction"})
    assert parse_obs(direction).hero == (5, 3)
    # at other requests the cursor may be elsewhere (a menu, a target)
    target = {"id": 4, "kind": "position", "prompt": "Where?",
              "x0": 1, "y0": 0, "x1": 79, "y1": 20}
    assert parse_obs(dict(cloud, need=target)).hero is None
    assert parse_obs(dict(cloud, cur=None)).hero is None
    # a drawn hero wins over the cursor
    drawn = dict(OBS, flags=[[5, 3, 1]], cur=[9, 9])
    assert parse_obs(drawn).hero == (5, 3)


def test_parse_facts_and_took_time() -> None:
    rec = dict(OBS, flags=[[5, 3, 1], [6, 3, 2 | 16]],
               need={"id": 4, "kind": "command", "took_time": False})
    o = parse_obs(rec)
    assert o.hero == (5, 3)
    assert o.where(Fact.PET) == [(6, 3)] and Fact.DETECTED in o.fact(6, 3)
    assert isinstance(o.need, KeyNeed) and o.need.took_time is False


def _sv(text: str) -> StatusValue:
    return StatusValue(text, "none", 0)


def test_stats_are_typed() -> None:
    st = Stats.parse({"hitpoints": _sv("12"), "hitpoints-max": _sv("16"),
                      "dungeon-level": _sv("Dlvl:3"), "hunger": _sv("Weak"),
                      "gold": _sv("$:42"), "armor-class": _sv("-2"),
                      "strength": _sv("18/50"), "time": _sv("901")})
    assert (st.hp, st.hp_max, st.depth, st.gold, st.ac, st.time) == (
        12, 16, 3, 42, -2, 901)
    assert st.hunger == "Weak" and st.strength == "18/50"
    assert st.xl is None and st.encumbrance is None
    named = Stats.parse({"dungeon-level": _sv("Home 1")})
    assert named.depth is None and named.level == "Home 1"


def _row(r: int, text: str, letter: str | None, selectable: bool = True) -> MenuRow:
    return MenuRow(r, text, selectable, ord(letter) if letter else None, None,
                   None, 0, "none", None)


def test_pick_row() -> None:
    rows = [_row(1, "Valkyrie <race> female <alignment>", None, False),
            _row(2, "a Priest", "p"), _row(3, "a Priestess", "P"),
            _row(4, "a Valkyrie", "v"), _row(5, "an Archeologist", "a")]
    assert pick_row(rows, "valkyrie").r == 4
    assert pick_row(rows, "Archeologist").r == 5
    assert pick_row(rows, "priest").r == 2  # whole-text match wins
    assert pick_row(rows, "v").r == 4 and pick_row(rows, 5).r == 5
    assert rows[3].letter == "v"
    for bad in ("Wizard", rows[0], "priestes s", "x", 1):
        with pytest.raises(ChoiceError) as e:
            pick_row(rows, bad)
        assert "v - a Valkyrie" in str(e.value) or "matches" in str(e.value)
    with pytest.raises(ChoiceError) as e:
        pick_row(rows + [_row(6, "a Valkyrie of Odin", "o")], "valk")
    assert e.value.choices == ["v - a Valkyrie", "o - a Valkyrie of Odin"]


def test_key_byte() -> None:
    assert key_byte("h") == 104
    assert key_byte("^D") == 4
    assert key_byte(27) == 27
    with pytest.raises(ValueError):
        key_byte("hj")


def _chunk(i: int, parts: list[dict[str, object]], last: bool) -> dict[str, object]:
    return {"v": 1, "ch": "control", "type": "chunk", "rid": 9, "i": i,
            "parts": parts, "last": last}


def test_chunks_assemble_and_reject() -> None:
    head: list[dict[str, object]] = [{"p": "h", "k": k, "val": v} for k, v in
            (("v", 1), ("ch", "player"), ("seq", 3), ("base", None))]
    c0 = _chunk(0, head + [{"p": "pal", "val": [0, " ", "none", 0, "none"]}], False)
    c1 = _chunk(1, [{"p": "msg", "val": {"e": 1, "text": "", "style": 0}},
                    {"p": "t", "k": "msg", "e": 1, "f": "text", "offset": 0,
                     "text": "long", "last": True},
                    {"p": "need", "val": {"id": 1, "kind": "key"}}], True)
    asm = ChunkAssembler()
    assert asm.feed(c0) == []
    assert asm.feed(c0) == []  # an identical retry is ignored
    (rec,) = asm.feed(c1)
    o = parse_obs(rec)
    assert o.messages[0].text == "long" and o.seq == 3
    bad = ChunkAssembler()
    with pytest.raises(WireError):
        bad.feed(c1)  # out of order


live = pytest.mark.skipif(not (layout().is_built() and layout().is_staged()),
                          reason="needs `nhsdk build`")


@live
def test_live_game() -> None:
    with Game.launch() as g:
        assert isinstance(g.need, YnNeed)
        g.press("n")
        assert isinstance(g.need, MenuNeed)
        with pytest.raises(InvalidAction):
            g.act({"menu": "m999", "commit": []})
        while isinstance(g.need, (MenuNeed, AckNeed)):
            if isinstance(g.need, AckNeed):
                g.ack()
                continue
            rows = g.menu_rows()
            headers = [r for r in rows if not r.selectable]
            if headers:
                with pytest.raises(ChoiceError):
                    g.select([headers[0]])
            texts = " ".join(r.text for r in rows if r.selectable)
            if "Valkyrie" in texts:
                g.select("valkyrie")
            elif "No, just start play" in texts:
                g.select("no, just start play")
            else:
                g.select([r for r in rows if r.selectable][:1])
        assert isinstance(g.need, KeyNeed) and g.need.kind == "command"
        assert g.need.took_time is None  # no command yet
        assert g.obs.find("@") and g.obs.hero == g.obs.cursor
        assert g.obs.where(Fact.PET)  # a Valkyrie starts with a kitten
        t0 = int(g.obs.status_text("time") or 0)
        g.keys("msms")  # 'm' forces the search even beside the kitten
        assert int(g.obs.status_text("time") or 0) > t0
        assert isinstance(g.need, KeyNeed) and g.need.took_time is True
        g.press("i")
        g.cancel()
        assert isinstance(g.need, KeyNeed) and g.need.took_time is False
        g.press("i")
        assert isinstance(g.need, MenuNeed)
        assert "a - " in g.text()
        g.cancel()
        assert isinstance(g.need, KeyNeed)
