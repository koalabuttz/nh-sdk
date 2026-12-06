"""A long-lived game session for one bot.

The session owns the launcher (and so the game) and listens on a Unix
socket.  Scripts attach with ``Game.connect(bot)``, act, and detach; the game
keeps waiting at the same prompt in between, which is what lets an agent
alternate between looking, writing code and running it.

Only one script controls the game at a time: a new connection replaces the
previous one.  On connect the session replays the handshake and the latest
snapshot, so the new controller starts from exactly what is on screen.

Saved games: if ``.nhsdk/bots/<bot>/save`` holds a save, the session restores
it and removes it (NetHack has one life per character).  When the player saves
with ``S``, the launcher writes the new save there.

Seeds: a new game may be started with a seed.  The launcher keeps the seed
with the save, so a restored game stays seeded; ``.nhsdk/bots/<bot>/seed``
records it for people, and is removed when an unseeded game starts.

Turn caps: ``--turn-cap N`` ends a new game's life after turn N, alive.  The
launcher keeps the cap with the save, so a restored life keeps it.

Evaluation log: the launcher appends what the engine recorded about each life
(levels reached, experience level, achievements, how it ended) to
``.nhsdk/eval/<bot>.jsonl``, labelled with the character id.  ``nhsdk score``
reads it.

Characters: every new game gets a fresh id in ``.nhsdk/bots/<bot>/character``
(its UTC start time and a random suffix).  A restored game keeps it, so a
script can tell "same character as my last run" from "a new one", seeded or
not, by comparing ``game.character`` with what it stored.
"""

from __future__ import annotations

import datetime
import json
import os
import secrets
import shutil
import signal
import socket
import sys
import threading
import time
from pathlib import Path
from typing import IO

from .paths import Layout, layout
from .transport import LauncherTransport
from .wire import JSON

ALLOWED_FROM_CLIENT = frozenset({"act", "get_page"})


def runtime_dir(lay: Layout, bot: str) -> Path:
    return lay.state / "bots" / bot


def pid_file(lay: Layout, bot: str) -> Path:
    """Holds the running session's process id, so ``nhsdk stop`` can end it."""
    return runtime_dir(lay, bot) / "session.pid"


def seed_file(lay: Layout, bot: str) -> Path:
    return runtime_dir(lay, bot) / "seed"


def recorded_seed(lay: Layout, bot: str) -> int | None:
    """The seed the bot's current or saved game was started with, if any."""
    try:
        return int(seed_file(lay, bot).read_text().strip())
    except (OSError, ValueError):
        return None


def character_file(lay: Layout, bot: str) -> Path:
    return runtime_dir(lay, bot) / "character"


def new_character_id() -> str:
    """A fresh id for a new character: its UTC start time and a random tag."""
    now = datetime.datetime.now(datetime.timezone.utc)
    return "%s-%s" % (now.strftime("%Y%m%dT%H%M%SZ"), secrets.token_hex(4))


def recorded_character(lay: Layout, bot: str) -> str | None:
    """The id of the bot's current or saved character, if it has one."""
    try:
        return character_file(lay, bot).read_text().strip() or None
    except OSError:
        return None


def has_save(lay: Layout, bot: str) -> bool:
    d = runtime_dir(lay, bot) / "save"
    return d.is_dir() and any(p.name != "META" and not p.name.startswith(".")
                              for p in d.iterdir())


class Session:
    def __init__(self, lay: Layout, bot: str, seed: int | None = None,
                 turn_cap: int | None = None) -> None:
        self.lay = lay
        self.bot = bot
        rt = runtime_dir(lay, bot)
        rt.mkdir(parents=True, exist_ok=True)
        save = rt / "save"
        restore: Path | None = None
        if has_save(lay, bot):
            restore = rt / "restoring"
            shutil.rmtree(restore, ignore_errors=True)
            save.rename(restore)
            seed = None  # the launcher reads it from the save
            turn_cap = None  # and the cap
        elif seed is not None:
            seed_file(lay, bot).write_text("%d\n" % seed)
        else:
            seed_file(lay, bot).unlink(missing_ok=True)
        if restore is None or recorded_character(lay, bot) is None:
            character_file(lay, bot).write_text(new_character_id() + "\n")
        # a restored life keeps the label stored with its save
        life = recorded_character(lay, bot) if restore is None else None
        self.transcript: IO[str] = open(rt / "transcript.jsonl", "a")
        self.game = LauncherTransport(lay, save_out=save, restore_in=restore,
                                      transcript=self.transcript, seed=seed,
                                      turn_cap=turn_cap,
                                      eval_out=lay.eval_log(bot), life=life)
        self.lock = threading.Lock()
        self.hello: JSON | None = None
        self.last_obs: JSON | None = None
        self.client: socket.socket | None = None
        self.restore = restore
        self.done = threading.Event()

    # -- game -> client ------------------------------------------------

    def pump_game(self) -> None:
        try:
            while True:
                rec = self.game.recv(timeout=10 ** 9)
                with self.lock:
                    if rec is None:
                        # The launcher's stream ended without a closing
                        # record; note the end in the transcript too.
                        rec = {"v": 1, "ch": "control", "type": "closed"}
                        self.transcript.write("< %s\n" % json.dumps(
                            rec, separators=(",", ":")))
                        self.transcript.flush()
                    t = rec.get("type")
                    if t == "hello":
                        self.hello = rec
                        if self.restore is not None:
                            # The save is now live in the episode: one life.
                            shutil.rmtree(self.restore, ignore_errors=True)
                            self.restore = None
                    elif t == "obs":
                        self.last_obs = rec
                    self._send(rec)
                    if t == "closed":
                        if self.restore is not None:
                            # Restore never started; keep the save.
                            shutil.rmtree(runtime_dir(self.lay, self.bot) / "save",
                                          ignore_errors=True)
                            self.restore.rename(runtime_dir(self.lay, self.bot) / "save")
                            self.restore = None
                        return
        finally:
            self.done.set()

    def _send(self, rec: JSON) -> None:
        if self.client is None:
            return
        try:
            self.client.sendall((json.dumps(rec, separators=(",", ":")) + "\n")
                                .encode("utf-8"))
        except OSError:
            self.client = None

    # -- client -> game ------------------------------------------------

    def pump_client(self, conn: socket.socket) -> None:
        buf = b""
        try:
            while True:
                data = conn.recv(65536)
                if not data:
                    return
                buf += data
                while b"\n" in buf:
                    line, buf = buf.split(b"\n", 1)
                    if not line.strip():
                        continue
                    with self.lock:
                        if conn is not self.client:
                            return  # replaced by a newer controller
                        try:
                            rec = json.loads(line)
                        except ValueError:
                            continue
                        if isinstance(rec, dict) and rec.get("type") in ALLOWED_FROM_CLIENT:
                            self.game.send(rec)
        except OSError:
            return

    def accept(self, conn: socket.socket) -> None:
        with self.lock:
            old, self.client = self.client, conn
            if old is not None:
                try:
                    old.close()
                except OSError:
                    pass
            if self.hello is not None:
                self._send(self.hello)
            if self.last_obs is not None:
                if self.done.is_set():
                    # The episode is over: show its last screen, but as
                    # waiting on nothing, so the client reads on to closed.
                    self._send(dict(self.last_obs, need=None))
                else:
                    self._send(self.last_obs)
            if self.done.is_set():
                self._send({"v": 1, "ch": "control", "type": "closed"})
        threading.Thread(target=self.pump_client, args=(conn,), daemon=True).start()

    # -- main ------------------------------------------------------------

    def serve(self) -> int:
        path = self.lay.socket(self.bot)
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            path.unlink()
        srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        srv.bind(str(path))
        os.chmod(path, 0o600)
        srv.listen(4)
        srv.settimeout(0.5)
        threading.Thread(target=self.pump_game, daemon=True).start()
        signal.signal(signal.SIGTERM, lambda *_: self.done.set())
        pid = pid_file(self.lay, self.bot)
        pid.write_text("%d\n" % os.getpid())
        try:
            while not self.done.is_set():
                try:
                    conn, _ = srv.accept()
                except socket.timeout:
                    continue
                self.accept(conn)
            # Give the last controller a moment to read the closing records.
            time.sleep(0.5)
        finally:
            srv.close()
            if path.exists():
                path.unlink()
            pid.unlink(missing_ok=True)
            self.game.close()
            self.transcript.close()
        return 0


def main(argv: list[str]) -> int:
    usage = "usage: python -m nhsdk.session BOT [--seed N] [--turn-cap N]"
    if not argv:
        print(usage, file=sys.stderr)
        return 2
    bot, rest = argv[0], argv[1:]
    opts: dict[str, int] = {}
    while rest:
        if len(rest) < 2 or rest[0] not in ("--seed", "--turn-cap") \
                or not rest[1].isdigit() or rest[0] in opts:
            print(usage, file=sys.stderr)
            return 2
        opts[rest[0]] = int(rest[1])
        rest = rest[2:]
    return Session(layout(), bot, opts.get("--seed"),
                   opts.get("--turn-cap")).serve()

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
