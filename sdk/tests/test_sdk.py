"""NH-SDK tests. The live tests need `nhsdk build` and skip without it."""

from __future__ import annotations

import pytest

from nhsdk import AckNeed, Game, InvalidAction, KeyNeed, MenuNeed, YnNeed, key_byte
from nhsdk.paths import layout
from nhsdk.wire import ChunkAssembler, WireError, parse_obs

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
            rows = [r for r in g.menu_rows() if r.selectable]
            pick = [r for r in rows if r.text.startswith(("a Valkyrie", "No, just"))]
            g.select((pick or rows)[:1])
        assert isinstance(g.need, KeyNeed) and g.need.kind == "command"
        assert g.obs.find("@")
        t0 = int(g.obs.status_text("time") or 0)
        g.keys("ss")
        assert int(g.obs.status_text("time") or 0) > t0
        g.press("i")
        assert isinstance(g.need, MenuNeed)
        assert "a - " in g.text()
        g.cancel()
        assert isinstance(g.need, KeyNeed)
