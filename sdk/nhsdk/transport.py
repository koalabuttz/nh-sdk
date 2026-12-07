"""Moving wire records between a script and a game.

A transport yields *logical* records (chunk streams already assembled) and
accepts client records (``act``, ``get_page``).  Two kinds exist:

* :class:`LauncherTransport` owns a game: it runs the trusted launcher
  (``src/nethack-agent``) as a child process for one episode.
* :class:`SocketTransport` talks to a running session (``nhsdk start``), so
  the game outlives any one script.
"""

from __future__ import annotations

import json
import os
import select
import socket
import subprocess
import time
from pathlib import Path
from typing import IO, Protocol

from .paths import Layout
from .wire import JSON, ChunkAssembler, WireError

# The launcher kills a worker after this many seconds of wall-clock life.  A
# coding agent may think for a long time between actions, so ask for a week.
EPISODE_DEADLINE = 7 * 24 * 3600


class Transport(Protocol):
    def send(self, obj: JSON) -> None: ...

    def recv(self, timeout: float) -> JSON | None:
        """The next logical record, or None once the stream has ended."""
        ...

    def close(self) -> None: ...


class LineReader:
    """Newline framing over a raw file descriptor, with a timeout."""

    def __init__(self, fd: int) -> None:
        self.fd = fd
        self.buf = b""
        self.eof = False

    def readline(self, timeout: float) -> bytes | None:
        deadline = time.monotonic() + timeout
        while b"\n" not in self.buf:
            if self.eof:
                if self.buf:
                    line, self.buf = self.buf, b""
                    return line
                return None
            left = deadline - time.monotonic()
            if left <= 0:
                raise TimeoutError("the game sent nothing for %.0f s" % timeout)
            r, _, _ = select.select([self.fd], [], [], min(left, 1.0))
            if not r:
                continue
            data = os.read(self.fd, 65536)
            if not data:
                self.eof = True
            self.buf += data
        line, self.buf = self.buf.split(b"\n", 1)
        return line


def check_turn_cap(cap: int) -> int:
    """A per-life turn cap: a whole number from 1 to 2**64 - 1."""
    if isinstance(cap, bool) or not isinstance(cap, int) \
            or not 0 < cap < 2 ** 64:
        raise ValueError("a turn cap is a whole number from 1 to 2**64-1: %r"
                         % (cap,))
    return cap


def check_seed(seed: int) -> int:
    """A game seed: a whole number from 0 to 2**64 - 1."""
    if isinstance(seed, bool) or not isinstance(seed, int) \
            or not 0 <= seed < 2 ** 64:
        raise ValueError("a seed is a whole number from 0 to 2**64-1: %r"
                         % (seed,))
    return seed


class LauncherTransport:
    """Run one episode through the trusted launcher."""

    def __init__(self, lay: Layout, *, save_out: Path | None = None,
                 restore_in: Path | None = None,
                 transcript: IO[str] | None = None,
                 seed: int | None = None,
                 turn_cap: int | None = None,
                 eval_out: Path | None = None,
                 life: str | None = None,
                 private_root: Path | None = None,
                 seed_file: Path | None = None) -> None:
        if not lay.is_built():
            raise RuntimeError("no agent build; run `nhsdk build` first")
        if not lay.is_staged():
            raise RuntimeError("no staged game data; run `nhsdk build` first")
        # The episode root holds the running game's files, its save and its
        # evaluation records; a benchmark run keeps it in a private folder.
        root = lay.episodes if private_root is None else private_root
        root.mkdir(parents=True, exist_ok=True)
        argv = [str(lay.launcher), "--worker", str(lay.worker),
                "--private-root", str(root), "--data", str(lay.data),
                "--sysconf", str(lay.sysconf),
                "--deadline", str(EPISODE_DEADLINE)]
        if save_out is not None:
            save_out.mkdir(parents=True, exist_ok=True)
            argv += ["--save-out", str(save_out)]
        if restore_in is not None:
            argv += ["--mode", "restore", "--restore-in", str(restore_in)]
        if seed is not None and seed_file is not None:
            # Any user can read a command line (ps), so a hidden seed goes
            # to the launcher in a file only this user can read.
            fd = os.open(seed_file, os.O_WRONLY | os.O_CREAT | os.O_TRUNC,
                         0o600)
            with os.fdopen(fd, "w") as f:
                f.write("%d\n" % check_seed(seed))
            argv += ["--seed-file", str(seed_file.resolve())]
        elif seed is not None:
            argv += ["--seed", str(check_seed(seed))]
        if turn_cap is not None:
            argv += ["--turn-cap", str(check_turn_cap(turn_cap))]
        if eval_out is not None:
            eval_out.parent.mkdir(parents=True, exist_ok=True)
            argv += ["--eval-out", str(eval_out.resolve())]
        if life is not None:
            argv += ["--life", life]
        self.proc = subprocess.Popen(argv, stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE,
                                     stderr=subprocess.DEVNULL)
        assert self.proc.stdout is not None and self.proc.stdin is not None
        self._stdin = self.proc.stdin
        self._reader = LineReader(self.proc.stdout.fileno())
        self._asm = ChunkAssembler()
        self._pending: list[JSON] = []
        self._transcript = transcript

    def send(self, obj: JSON) -> None:
        line = json.dumps(obj, separators=(",", ":"))
        if self._transcript is not None:
            self._transcript.write("> %s\n" % line)
            self._transcript.flush()
        try:
            self._stdin.write((line + "\n").encode("utf-8"))
            self._stdin.flush()
        except BrokenPipeError:
            pass  # the episode is over; recv() will report it

    def recv(self, timeout: float) -> JSON | None:
        while not self._pending:
            raw = self._reader.readline(timeout)
            if raw is None:
                return None
            text = raw.decode("utf-8").strip()
            if not text:
                continue
            if self._transcript is not None:
                self._transcript.write("< %s\n" % text)
                self._transcript.flush()
            rec = json.loads(text)
            if not isinstance(rec, dict):
                raise WireError("record is not a JSON object")
            if rec.get("type") == "chunk":
                # Chunk acknowledgement is transport bookkeeping (section 8.2).
                self.send({"v": 1, "type": "ack_chunk", "rid": rec["rid"],
                           "i": rec["i"]})
            self._pending.extend(self._asm.feed(rec))
        return self._pending.pop(0)

    def close(self) -> None:
        try:
            self._stdin.close()
        except OSError:
            pass
        try:
            self.proc.wait(timeout=30)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()


class SocketTransport:
    """Connect to a session started with ``nhsdk start``."""

    def __init__(self, path: Path) -> None:
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            self.sock.connect(str(path))
        except OSError as e:
            self.sock.close()
            raise ConnectionError(
                "no session at %s (start one with `nhsdk start`): %s"
                % (path, e)) from e
        self._reader = LineReader(self.sock.fileno())

    def send(self, obj: JSON) -> None:
        try:
            self.sock.sendall((json.dumps(obj, separators=(",", ":")) + "\n")
                              .encode("utf-8"))
        except OSError:
            pass  # recv() reports the end of the session

    def recv(self, timeout: float) -> JSON | None:
        while True:
            raw = self._reader.readline(timeout)
            if raw is None:
                return None
            text = raw.decode("utf-8").strip()
            if text:
                rec = json.loads(text)
                if not isinstance(rec, dict):
                    raise WireError("record is not a JSON object")
                return rec

    def close(self) -> None:
        self.sock.close()
