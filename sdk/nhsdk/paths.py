"""Where NH-SDK finds the game build, its staged data, and the bot folders."""

from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass
from pathlib import Path


def repo_root() -> Path:
    """The nh-sdk checkout: ``$NHSDK_ROOT``, else found from this file."""
    env = os.environ.get("NHSDK_ROOT")
    if env:
        return Path(env).resolve()
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "win" / "agent").is_dir() and (parent / "sys" / "unix").is_dir():
            return parent
    raise RuntimeError("cannot find the nh-sdk checkout; set NHSDK_ROOT")


@dataclass(frozen=True, slots=True)
class Layout:
    root: Path

    @property
    def worker(self) -> Path:
        return self.root / "src" / "nethack"

    @property
    def launcher(self) -> Path:
        return self.root / "src" / "nethack-agent"

    @property
    def state(self) -> Path:
        """Untracked working state: episode roots, runtime files, caches.

        ``$NHSDK_STATE`` moves it out of the checkout.  A benchmark container
        uses that to give the bot a folder of its own while the game build
        stays read-only under a root-owned checkout (``nhsdk.harbor``).
        """
        env = os.environ.get("NHSDK_STATE")
        if env:
            return Path(env).resolve()
        return self.root / ".nhsdk"

    @property
    def data(self) -> Path:
        """The staged game data, built with the checkout."""
        return self.root / ".nhsdk" / "data"

    @property
    def sysconf(self) -> Path:
        return self.data / "sysconf"

    @property
    def episodes(self) -> Path:
        return self.state / "episodes"

    def eval_log(self, name: str) -> Path:
        """The evaluation log the launcher appends a bot's lives to.

        Written from the engine's records, outside the bot folder, and never
        sent to a script: it is what a benchmark scores (``nhsdk score``).
        """
        return self.state / "eval" / ("%s.jsonl" % name)

    @property
    def bots(self) -> Path:
        return self.root / "bots"

    def bot(self, name: str) -> Path:
        return self.bots / name

    def save_dir(self, name: str) -> Path:
        """Where a bot's saved game lives between sessions."""
        return self.bot(name) / "save"

    def socket(self, name: str) -> Path:
        # Unix socket paths are limited to ~100 bytes, so they live in /tmp.
        base = Path(os.environ.get("XDG_RUNTIME_DIR") or tempfile.gettempdir())
        return base / "nhsdk" / ("%s.sock" % name)

    def is_built(self) -> bool:
        return self.worker.is_file() and self.launcher.is_file()

    def is_staged(self) -> bool:
        return (self.data / "nhdat").is_file() and self.sysconf.is_file()


def layout() -> Layout:
    return Layout(repo_root())
