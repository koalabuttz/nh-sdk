"""The reference wiki: links resolve, switch markers pair up, pages are fresh."""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

from nhsdk import bench

ROOT = Path(__file__).resolve().parents[2]


def test_reference_paths_exist() -> None:
    for name in bench.reference_paths():
        assert (ROOT / name).is_dir(), name


def test_wiki_links_resolve() -> None:
    bad: list[str] = []
    for page in (ROOT / "wiki").rglob("*.md"):
        for m in re.finditer(r"\]\(([^)\s#]+)(?:#[^)]*)?\)", page.read_text()):
            target = m.group(1)
            if target.startswith("http"):
                continue
            if not (page.parent / target).exists():
                bad.append(f"{page.relative_to(ROOT)} -> {target}")
    assert not bad, bad


def test_guide_wiki_block_pairs() -> None:
    text = (ROOT / "CLAUDE.md").read_text()
    assert text.count("<!-- wiki:start -->") == 1
    assert text.count("<!-- wiki:end -->") == 1
    assert text.index("<!-- wiki:start -->") < text.index("<!-- wiki:end -->")


def test_generated_pages_are_fresh() -> None:
    for tool in ("gen_tables.py", "gen_roles.py"):
        r = subprocess.run([sys.executable, str(ROOT / "tools" / "wiki" / tool),
                            "--check"], capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
