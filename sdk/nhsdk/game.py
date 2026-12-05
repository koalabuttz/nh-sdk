"""The raw tier: a synchronous handle on one NetHack game.

``Game`` does exactly what a human at the keyboard can do, no more: read the
screen, press keys, answer prompts, choose menu rows, acknowledge text.  It
makes no gameplay decisions.  Each action blocks until the game is waiting on
the player again, so a script always acts on a fresh, complete snapshot.
"""

from __future__ import annotations

from pathlib import Path
from types import TracebackType
from typing import IO, Iterable, Sequence

from .paths import Layout, layout
from .transport import LauncherTransport, SocketTransport, Transport
from .wire import (
    JSON, AckNeed, Closed, Hello, Invalid, KeyNeed, LineNeed, MenuNeed,
    MenuRow, Need, Obs, Page, PositionNeed, Row, TextRow, WireError, YnNeed,
    parse_record,
)

ESC = 27
DEFAULT_TIMEOUT = 60.0


class GameOver(Exception):
    """The episode has closed (death, quit, save, or the session ended)."""


class InvalidAction(Exception):
    """The game refused the action. The same request is still open; no turn passed.

    ``code`` is one of ``schema``, ``stale``, ``kind``, ``range``,
    ``incomplete`` (see doc/agent-interface.md section 8), or ``choice`` for a
    :class:`ChoiceError`, which the SDK raises before sending anything.
    """

    def __init__(self, code: str, action: JSON, message: str | None = None) -> None:
        super().__init__(message or "game refused %r: %s" % (action, code))
        self.code = code
        self.action = action


class ChoiceError(InvalidAction):
    """``select`` could not pick exactly one row, so nothing was sent.

    Raised for a header row, a letter or text that matches no selectable row,
    or text that matches several.  ``choices`` lists the selectable rows as
    ``"a - text"`` lines.  The menu is still open and no turn passed.
    """

    def __init__(self, what: str, choices: Sequence[str]) -> None:
        super().__init__("choice", {"select": what},
                         "%s; the selectable rows are:\n  %s"
                         % (what, "\n  ".join(choices) or "(none)"))
        self.choices = list(choices)


def _norm(text: str) -> str:
    t = " ".join(text.lower().split())
    for article in ("a ", "an ", "the "):
        if t.startswith(article):
            return t[len(article):]
    return t


def _row_label(r: MenuRow) -> str:
    return "%s - %s" % (r.letter, r.text) if r.letter else "(r%d) %s" % (r.r, r.text)


def pick_row(rows: Sequence[MenuRow], want: MenuRow | int | str) -> MenuRow:
    """Resolve one ``select`` argument to exactly one selectable row.

    ``want`` may be a row, a row id, an item letter (one character), or text.
    Text matches case-insensitively, ignoring a leading article: a row whose
    whole text equals it wins, otherwise it must be part of exactly one row.
    Anything else raises :class:`ChoiceError`; there is no default.
    """
    sel = [r for r in rows if r.selectable]
    labels = [_row_label(r) for r in sel]
    if isinstance(want, MenuRow):
        if not want.selectable or want not in sel:
            raise ChoiceError("%r is a header or not in this menu" % want.text,
                              labels)
        return want
    if isinstance(want, int):
        hit = [r for r in sel if r.r == want]
        if not hit:
            raise ChoiceError("row id %d is not a selectable row" % want, labels)
        return hit[0]
    if len(want) == 1:
        hit = [r for r in sel if r.letter == want]
        if len(hit) != 1:
            raise ChoiceError("no selectable row has the letter %r" % want, labels)
        return hit[0]
    n = _norm(want)
    exact = [r for r in sel if _norm(r.text) == n]
    if len(exact) == 1:
        return exact[0]
    part = [r for r in sel if n in _norm(r.text)]
    if len(part) == 1:
        return part[0]
    if not part:
        raise ChoiceError("no selectable row matches %r" % want, labels)
    raise ChoiceError("%r matches %d rows" % (want, len(part)),
                      [_row_label(r) for r in part])


def key_byte(key: str | int) -> int:
    """``'h'`` -> 104, ``'^D'`` -> 4 (control), ``27`` -> 27."""
    if isinstance(key, int):
        b = key
    elif len(key) == 2 and key[0] == "^":
        b = ord(key[1].upper()) & 0x1F
    elif len(key) == 1:
        b = ord(key)
    else:
        raise ValueError("a key is one character, '^X', or a byte: %r" % key)
    if not 1 <= b <= 255:
        raise ValueError("key byte out of range: %r" % key)
    return b


class Game:
    def __init__(self, transport: Transport, timeout: float = DEFAULT_TIMEOUT) -> None:
        self._t = transport
        self.timeout = timeout
        self.hello: Hello | None = None
        self._obs: Obs | None = None
        self._closed = False
        self._pages: dict[tuple[int, str], list[Row]] = {}
        self._wait()

    # ------------------------------------------------------------ opening

    @classmethod
    def launch(cls, *, lay: Layout | None = None, save_out: Path | None = None,
               restore_in: Path | None = None,
               transcript: IO[str] | None = None,
               timeout: float = DEFAULT_TIMEOUT) -> Game:
        """Start a fresh episode owned by this process."""
        t = LauncherTransport(lay or layout(), save_out=save_out,
                              restore_in=restore_in, transcript=transcript)
        return cls(t, timeout)

    @classmethod
    def connect(cls, bot: str, *, lay: Layout | None = None,
                timeout: float = DEFAULT_TIMEOUT) -> Game:
        """Attach to the running session for ``bot`` (see ``nhsdk start``)."""
        return cls(SocketTransport((lay or layout()).socket(bot)), timeout)

    def close(self) -> None:
        """Detach. For a launched game this ends the episode."""
        self._t.close()

    def __enter__(self) -> Game:
        return self

    def __exit__(self, et: type[BaseException] | None, ev: BaseException | None,
                 tb: TracebackType | None) -> None:
        self.close()

    # ------------------------------------------------------------ state

    @property
    def closed(self) -> bool:
        return self._closed

    @property
    def obs(self) -> Obs:
        """The latest snapshot."""
        if self._obs is None:
            raise GameOver("the game closed before showing anything")
        return self._obs

    @property
    def need(self) -> Need | None:
        """What the game is waiting for, or None once it has closed."""
        return None if self._closed or self._obs is None else self._obs.need

    def pages(self) -> list[Row]:
        """All rows of the menu or text the current request shows.

        Fetching is what the protocol counts as delivery, so a menu cannot be
        answered and a text cannot be acknowledged until this has run (the
        answer methods call it for you).
        """
        need = self._require()
        if not isinstance(need, (MenuNeed, AckNeed)) or need.pages == 0:
            return []
        key = (need.id, need.content)
        if key in self._pages:
            return self._pages[key]
        for k in range(need.pages):
            self._t.send({"v": 1, "type": "get_page", "id": need.id,
                          "content": need.content, "page": k})
        got: dict[int, Sequence[Row]] = {}
        while len(got) < need.pages:
            rec = self._recv()
            if isinstance(rec, Page) and rec.content == need.content:
                got[rec.page] = rec.rows
            elif isinstance(rec, Invalid):
                raise InvalidAction(rec.code, {"get_page": need.content})
            elif isinstance(rec, (Obs, Closed)):
                raise WireError("game moved on while pages were requested")
        rows = [r for k in sorted(got) for r in got[k]]
        self._pages = {key: rows}
        return rows

    def menu_rows(self) -> list[MenuRow]:
        """Every entry of the current menu, headers included.

        Check ``row.selectable``: headers (such as "Valkyrie <race> female
        <alignment>" over the creation menus) cannot be selected, and
        ``select`` refuses them.  ``row.letter`` is the item letter as text.
        """
        return [r for r in self.pages() if isinstance(r, MenuRow)]

    def text(self) -> str:
        """The current menu or text window as plain text, with item letters."""
        lines = []
        for r in self.pages():
            if isinstance(r, MenuRow) and r.key is not None and r.selectable:
                lines.append("%c - %s" % (r.key, r.text))
            else:
                lines.append(r.text)
        return "\n".join(lines)

    def screen(self) -> str:
        """What a player would see: messages, the map, and the status lines."""
        o = self.obs
        out = [m.text for m in o.messages]
        out += [r.rstrip() for r in o.rows()]
        s = {k: v.text for k, v in o.status.items()}
        out.append(" ".join(v for k, v in s.items()
                            if k in ("title", "strength", "dexterity",
                                     "constitution", "intelligence", "wisdom",
                                     "charisma", "alignment")))
        bottom = ["%s:%s" % (k, v) for k, v in s.items()
                  if k in ("dungeon-level", "gold", "hitpoints",
                           "hitpoints-max", "power", "power-max",
                           "armor-class", "experience-level", "time",
                           "hunger")]
        bottom += [c.text for c in o.conditions]
        out.append(" ".join(bottom))
        need = self.need
        if need is not None:
            prompt: str | None = getattr(need, "prompt", None)
            out.append("[need %s%s]" % (need.kind, ": " + prompt if prompt else ""))
        elif self._closed:
            out.append("[episode closed]")
        return "\n".join(out)

    # ------------------------------------------------------------ actions

    def act(self, action: JSON) -> Obs:
        """Send one raw wire action for the current request (section 11.2)."""
        need = self._require()
        self._t.send({"v": 1, "type": "act", "id": need.id, "action": action})
        while True:
            rec = self._recv()
            if isinstance(rec, Invalid):
                raise InvalidAction(rec.code, action)
            if isinstance(rec, Obs):
                self._wait(first=rec)
                return self.obs
            if isinstance(rec, Closed):
                return self.obs

    def press(self, key: str | int) -> Obs:
        """Press one key: a command, a direction, a yes/no answer, or Escape."""
        need = self._require()
        b = key_byte(key)
        if isinstance(need, YnNeed):
            return self.act({"yn": b})
        return self.act({"key": b})

    def keys(self, keys: str | Iterable[str | int]) -> Obs:
        """Press several keys in order, each answering whatever is asked next."""
        for k in keys:
            if self.closed:
                break
            self.press(k)
        return self.obs

    def type(self, text: str) -> Obs:
        """Answer a line or extended-command prompt."""
        need = self._require()
        if not isinstance(need, LineNeed):
            raise InvalidAction("kind", {"text": text})
        return self.act({"text": text})

    def count(self, key: str | int, n: int) -> Obs:
        """Answer a counted yes/no prompt (for example how many to drop)."""
        return self.act({"yn": key_byte(key), "count": n})

    def select(self, rows: Iterable[MenuRow | int | str] | str,
               count: int = -1) -> Obs:
        """Commit the final selection for the current menu. ``[]`` selects nothing.

        Name each row by the row itself, its row id, its item letter
        (``"a"``), or its text (``"Valkyrie"``, ``"no, just start play"``); a
        single string names one row.  Text is case-insensitive and ignores a
        leading article.  Each name must pick exactly one selectable row, or
        :class:`ChoiceError` lists the rows and nothing is sent.
        """
        need = self._require()
        if not isinstance(need, MenuNeed):
            raise InvalidAction("kind", {"menu": None})
        menu = self.menu_rows()
        wants = [rows] if isinstance(rows, str) else list(rows)
        ids = [pick_row(menu, w).r for w in wants]
        return self.act({"menu": need.menu, "commit": [[r, count] for r in ids]})

    def position(self, x: int, y: int) -> Obs:
        """Answer a position request with a map square."""
        return self.act({"position": [x, y], "mod": 0})

    def ack(self) -> Obs:
        """Acknowledge a text display (``--More--``, a text window)."""
        self.pages()
        return self.act({"ack": True})

    def cancel(self) -> Obs:
        """Escape out of the current menu, line or prompt."""
        need = self._require()
        if isinstance(need, (KeyNeed, YnNeed, PositionNeed)):
            return self.press(ESC)
        return self.act({"cancel": True})

    # ------------------------------------------------------------ internals

    def _require(self) -> Need:
        need = self.need
        if need is None:
            raise GameOver("the episode has closed")
        return need

    def _recv(self) -> Hello | Obs | Page | Invalid | Closed:
        raw = self._t.recv(self.timeout)
        if raw is None:
            self._closed = True
            return Closed()
        rec = parse_record(raw)
        if isinstance(rec, Closed):
            self._closed = True
        elif isinstance(rec, Hello):
            self.hello = rec
        return rec if rec is not None else self._recv()

    def _wait(self, first: Obs | None = None) -> None:
        """Read until the game waits on the player or the episode closes."""
        rec: Hello | Obs | Page | Invalid | Closed | None = first
        while True:
            if rec is None:
                rec = self._recv()
            if isinstance(rec, Obs):
                self._obs = rec
                if rec.need is not None:
                    return
            elif isinstance(rec, Closed):
                return
            rec = None


__all__ = ["Game", "GameOver", "InvalidAction", "ChoiceError", "pick_row",
           "key_byte", "ESC", "TextRow"]
