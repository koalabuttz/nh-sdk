"""NH-Bench seed sets: which games a benchmark run plays.

A set is a key and a count.  Seed ``i`` of a set is the first 63 bits of
``HMAC-SHA256(key, "nh-bench\\0<version>\\0<set>\\0<i>")``, the scheme
NetHackers uses for its arena (``arena/seeds.py``), so every model plays
seed ``i`` in position ``i`` and a set needs nothing stored but its key.
The engine builds every level from the game seed, the dungeon and the level
number (``src/rnd.c``), so one seed fixes the whole dungeon.

Three sets:

- ``dev``: the development set, 20 seeds from the literal key ``public``.
  Anyone can derive it and practise on it; it answers "how good is the
  system on seeds it could tune against".
- ``heldout``: the scoring set, 30 seeds from a secret key that never enters
  a task image, a bot folder or a log the agent can read.  Results record
  only the key's fingerprint, ``sha256(key)``, so mixed keys can be caught
  without revealing one.  Rotating the key starts a new epoch.
- ``calibration``: seed set A (101 to 120), the seeds of playtest batches 3
  and 4 and the dive test, so the benchmark can be tied to that data.

A run plays a set as groups of :data:`GROUP_SIZE` seeds: group ``k`` is
seeds ``5k`` to ``5k + 4`` in order, one life each, and the bot keeps its
notes from life to life within a group (``nhsdk bench run``).
"""

from __future__ import annotations

import hashlib
import hmac
import os
from dataclasses import dataclass
from pathlib import Path

#: Changing the derivation changes this, so old and new seeds never mix.
VERSION = "v1"

#: Lives per group: a bot keeps its notes within a group, not across groups.
GROUP_SIZE = 5

#: Seeds are kept to 63 bits, as NetHackers does, so they survive any
#: signed 64-bit consumer; the engine takes up to 2**64 - 1.
_MASK = (1 << 63) - 1

DEV_KEY = b"public"

#: Where ``nhsdk bench`` looks for the held-out key when none is given:
#: the environment variable holds the key itself, the file holds it as its
#: whole content (surrounding whitespace ignored).
KEY_ENV = "NHBENCH_KEY"
KEY_FILE_ENV = "NHBENCH_KEY_FILE"

#: Seed set A, the calibration set (playtest batches 3 and 4, the dive test).
CALIBRATION: tuple[int, ...] = tuple(range(101, 121))

SIZES = {"dev": 20, "heldout": 30, "calibration": len(CALIBRATION)}


def derive(key: bytes, set_name: str, index: int,
           version: str = VERSION) -> int:
    """Seed ``index`` of the set ``set_name`` under ``key``."""
    if not key:
        raise ValueError("a seed key must not be empty")
    if index < 0:
        raise ValueError("a seed index is 0 or more")
    msg = "nh-bench\0%s\0%s\0%d" % (version, set_name, index)
    digest = hmac.new(key, msg.encode(), hashlib.sha256).digest()
    return int.from_bytes(digest[:8], "big") & _MASK


def fingerprint(key: bytes) -> str:
    """sha256 of the key, hex: names a key without revealing it."""
    return hashlib.sha256(key).hexdigest()


@dataclass(frozen=True, slots=True)
class SeedSet:
    """A named list of seeds, played in order."""
    name: str
    seeds: tuple[int, ...]
    #: sha256 of the key the seeds came from; None for the calibration set.
    key_fingerprint: str | None

    def __len__(self) -> int:
        return len(self.seeds)

    @property
    def groups(self) -> int:
        """How many groups of :data:`GROUP_SIZE` the set holds."""
        return -(-len(self.seeds) // GROUP_SIZE)

    def group(self, k: int) -> tuple[int, ...]:
        """The seeds of group ``k`` (0-based), in playing order."""
        if not 0 <= k < self.groups:
            raise ValueError("set %s has groups 0 to %d, not %d"
                             % (self.name, self.groups - 1, k))
        return self.seeds[k * GROUP_SIZE:(k + 1) * GROUP_SIZE]


def read_key(key_file: Path | None = None) -> bytes:
    """The held-out key: from ``key_file``, else $NHBENCH_KEY_FILE, else
    $NHBENCH_KEY.  Raises ``LookupError`` when there is none."""
    path = key_file
    if path is None and os.environ.get(KEY_FILE_ENV):
        path = Path(os.environ[KEY_FILE_ENV])
    if path is not None:
        key = path.read_bytes().strip()
    else:
        key = os.environ.get(KEY_ENV, "").strip().encode()
    if not key:
        raise LookupError("no held-out key: pass --key-file, or set %s or %s"
                          % (KEY_FILE_ENV, KEY_ENV))
    if key == DEV_KEY:
        raise ValueError("the held-out key must not be the public key")
    return key


def seed_set(name: str, key: bytes | None = None,
             size: int | None = None) -> SeedSet:
    """The set called ``name``: ``dev``, ``heldout`` (needs ``key``) or
    ``calibration``.  ``size`` overrides the standard size."""
    if name not in SIZES:
        raise ValueError("no seed set %r (dev, heldout, calibration)" % name)
    n = SIZES[name] if size is None else size
    if n <= 0:
        raise ValueError("a seed set has at least one seed")
    if name == "calibration":
        if n > len(CALIBRATION):
            raise ValueError("the calibration set has %d seeds"
                             % len(CALIBRATION))
        return SeedSet(name, CALIBRATION[:n], None)
    if name == "dev":
        k = DEV_KEY
    else:
        if key is None:
            raise LookupError("the held-out set needs its key")
        k = key
    return SeedSet(name, tuple(derive(k, name, i) for i in range(n)),
                   fingerprint(k))
