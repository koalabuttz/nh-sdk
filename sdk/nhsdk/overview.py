"""The ``^O`` dungeon overview, parsed.

``^O`` (``#overview``) lists, for each dungeon branch the hero has been in,
the levels of interest, marks the level the hero is on, and names the
branch stairs it has seen ("Stairs down to The Gnomish Mines.").  It is
text a player reads, so a script may read it too.  Reading it by line
matching has burned agents: the line "Stairs down to The Gnomish Mines."
contains "Mines" on a level of the main dungeon.  This parser keeps the
three things apart: the branch (the section header), the level, and the
branch stairs.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Sequence

# "The Gnomish Mines: levels 3 to 4", "The Dungeons of Doom:", "Fort Ludios:"
_SECTION = re.compile(
    r"^(?P<name>\S.*?):(?: levels (?P<lo>\d+) (?:up )?to (?P<hi>\d+))?\s*$")
# "Level 3: <- You are here." / 'Level 4: "notes" <- You were here.'
_LEVEL = re.compile(
    r"^\s*Level (?P<n>\d+):(?: \"(?P<note>.*?)\")?"
    r"(?P<here> <- You (?:are|were|left from) here\.)?\s*$")
# "Stairs down to The Gnomish Mines." / "Stairs up to The Dungeons of Doom, level 2."
_BRANCH = re.compile(
    r"^\s*(?P<kind>Stairs down|Stairs up|One way stairs down|One way stairs up"
    r"|Portal|Sealed portal|Connection) to (?P<to>.+?)(?:, level (?P<lvl>\d+))?\.\s*$")


@dataclass(frozen=True, slots=True)
class BranchLink:
    """A way into another branch, as ``^O`` lists it under a level."""

    kind: str               # "Stairs down", "Stairs up", "Portal", ...
    to: str                 # the branch it leads to: "The Gnomish Mines"
    level: int | None = None  # the depth it arrives at, when the line says


@dataclass(frozen=True, slots=True)
class OverviewLevel:
    depth: int
    here: bool                          # "<- You are here."
    notes: tuple[str, ...] = ()         # "A fountain.", "Unsolved.", "Oracle of Delphi."...
    branches: tuple[BranchLink, ...] = ()
    annotation: str | None = None       # a note the player attached (^N)


@dataclass(frozen=True, slots=True)
class OverviewSection:
    """One dungeon branch the hero has been in."""

    name: str                           # "The Dungeons of Doom"
    first: int | None                   # shallowest depth the header names
    last: int | None                    # deepest depth reached
    levels: tuple[OverviewLevel, ...] = ()


@dataclass(frozen=True, slots=True)
class Overview:
    sections: tuple[OverviewSection, ...]
    text: str = ""

    @property
    def here(self) -> tuple[OverviewSection, OverviewLevel] | None:
        """The section and level carrying "<- You are here."."""
        for s in self.sections:
            for lv in s.levels:
                if lv.here:
                    return s, lv
        return None

    @property
    def branch(self) -> str | None:
        """The name of the branch the hero is in ("The Gnomish Mines")."""
        h = self.here
        return h[0].name if h else None

    @property
    def in_mines(self) -> bool:
        """The hero is on a level of The Gnomish Mines (not just near its stairs)."""
        return self.branch == "The Gnomish Mines"

    def branch_stairs(self, to: str | None = None) -> list[tuple[int, BranchLink]]:
        """``(depth, link)`` for every branch staircase or portal seen.

        With ``to``, only those whose destination name contains it
        (case-insensitive): ``overview.branch_stairs("mines")``.
        """
        out: list[tuple[int, BranchLink]] = []
        for s in self.sections:
            for lv in s.levels:
                for b in lv.branches:
                    if to is None or to.lower() in b.to.lower():
                        out.append((lv.depth, b))
        return out


def parse_overview(lines: Sequence[str]) -> Overview:
    """Parse the lines of the ``^O`` text."""
    sections: list[OverviewSection] = []
    name: str | None = None
    span: tuple[int | None, int | None] = (None, None)
    levels: list[OverviewLevel] = []
    cur: dict[str, object] | None = None

    def close_level() -> None:
        nonlocal cur
        if cur is not None:
            levels.append(OverviewLevel(
                int(str(cur["depth"])), bool(cur["here"]),
                tuple(cur["notes"]),  # type: ignore[arg-type]
                tuple(cur["branches"]),  # type: ignore[arg-type]
                cur["annotation"] if isinstance(cur["annotation"], str) else None))
            cur = None

    def close_section() -> None:
        nonlocal name, levels
        close_level()
        if name is not None:
            sections.append(OverviewSection(name, span[0], span[1], tuple(levels)))
        name, levels = None, []

    for raw in lines:
        line = raw.rstrip()
        if not line.strip():
            continue
        lv = _LEVEL.match(line)
        if lv is not None:
            close_level()
            cur = {"depth": int(lv["n"]), "here": lv["here"] is not None,
                   "notes": [], "branches": [], "annotation": lv["note"]}
            continue
        if not line[0].isspace():
            sec = _SECTION.match(line)
            if sec is not None:
                close_section()
                name = sec["name"]
                span = (int(sec["lo"]) if sec["lo"] else None,
                        int(sec["hi"]) if sec["hi"] else None)
                continue
        if cur is None:
            continue
        br = _BRANCH.match(line)
        if br is not None:
            lst = cur["branches"]
            assert isinstance(lst, list)
            lst.append(BranchLink(br["kind"], br["to"],
                                  int(br["lvl"]) if br["lvl"] else None))
        else:
            notes = cur["notes"]
            assert isinstance(notes, list)
            notes.append(line.strip())
    close_section()
    return Overview(tuple(sections), "\n".join(lines))
