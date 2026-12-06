"""Tests for the nhsdk command line that need no game."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from nhsdk.cli import final_messages, load_script, main
from nhsdk.game import waiting_line
from nhsdk.paths import Layout
from nhsdk.wire import KeyNeed, YnNeed


def test_bug_report_appends(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                            capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setenv("NHSDK_ROOT", str(tmp_path))
    assert main(["bug-report", "--bot", "hk1", "settle", "answered", "n"]) == 0
    assert main(["bug-report", "second"]) == 0
    text = (tmp_path / "reports" / "inbox.md").read_text()
    assert "bot hk1:\n  settle answered n\n" in text
    assert text.count("commit ") == 2 and text.endswith("  second\n")
    assert "Keep going" in capsys.readouterr().out


def _obs(seq: int, msgs: list[tuple[int, str]]) -> str:
    rec = {"v": 1, "ch": "player", "type": "obs", "d": seq, "seq": seq,
           "base": None, "s": {}, "cond": [], "pal": [[0, " ", "none", 0, "none"]],
           "map": [], "flags": [], "cur": None,
           "msg": [{"e": e, "text": t, "style": 0} for e, t in msgs],
           "hist": [], "windows": [], "need": None}
    return "< " + json.dumps(rec) + "\n"


def test_final_messages_reads_the_last_episode(tmp_path: Path) -> None:
    lay = Layout(tmp_path)
    t = tmp_path / ".nhsdk" / "bots" / "b1" / "transcript.jsonl"
    t.parent.mkdir(parents=True)
    hello = '< {"v":1,"ch":"control","type":"hello","d":1,"profile":"p","policy":"q"}\n'
    t.write_text(hello + _obs(1, [(1, "old episode")]) + '> {"type":"act"}\n'
                 + hello + _obs(1, [(1, "The jackal bites!")])
                 + _obs(2, [(1, "The jackal bites!"), (2, "You die...")])
                 + "< not json\n")
    assert final_messages(lay, "b1") == ["The jackal bites!", "You die..."]
    assert final_messages(lay, "nobody") == []


def test_final_messages_include_the_ending(tmp_path: Path) -> None:
    lay = Layout(tmp_path)
    t = tmp_path / ".nhsdk" / "bots" / "b2" / "transcript.jsonl"
    t.parent.mkdir(parents=True)

    def page(content: str, lines: list[str]) -> str:
        rec = {"v": 1, "ch": "control", "type": "page", "content": content,
               "page": 0, "pages": 1,
               "rows": [{"text": x, "style": 0} for x in lines]}
        return "< " + json.dumps(rec) + "\n"

    hello = '< {"v":1,"ch":"control","type":"hello","d":1,"profile":"p","policy":"q"}\n'
    t.write_text(hello + _obs(1, [(1, "You die...")])
                 + page("c3", ["Str:16 Dex:12"])          # an answered question
                 + page("c4", ["      |  Agent   |", "      |  0 Au    |",
                               "      | killed by|", "      | a jackal |",
                               "", "Goodbye Agent the Valkyrie..."])
                 + '< {"v":1,"ch":"control","type":"closed"}\n')
    assert final_messages(lay, "b2") == [
        "You die...", "Tombstone: Agent, 0 Au, killed by a jackal",
        "Goodbye Agent the Valkyrie..."]


def test_waiting_line_names_the_answer() -> None:
    assert "took NO time" in waiting_line(KeyNeed(1, "command", None, False), False)
    item = YnNeed(2, "What do you want to eat? [de or ?*]", None, None, False)
    assert "game.select(letter)" in waiting_line(item, False)
    q = YnNeed(3, "Really attack the hobbit?", "yn", 110, False)
    assert "game.press(answer)" in waiting_line(q, False)
    assert waiting_line(None, True) == "[episode closed]"


def test_scripts_may_use_dataclasses(tmp_path: Path) -> None:
    script = tmp_path / "dc.py"
    script.write_text(
        "from __future__ import annotations\n"
        "from dataclasses import dataclass\n\n\n"
        "@dataclass\n"
        "class Plan:\n"
        "    goal: str = 'down'\n\n\n"
        "def main(game: object) -> None:\n"
        "    print(Plan().goal)\n")
    mod = load_script(script)
    assert mod is not None and mod.Plan().goal == "down"
