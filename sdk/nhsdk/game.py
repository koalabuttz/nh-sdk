"""The raw tier: a synchronous handle on one NetHack game.

``Game`` does exactly what a human at the keyboard can do, no more: read the
screen, press keys, answer prompts, choose menu rows, acknowledge text.  It
makes no gameplay decisions.  Each action blocks until the game is waiting on
the player again, so a script always acts on a fresh, complete snapshot.
"""

from __future__ import annotations

import functools
from pathlib import Path
from types import TracebackType
from typing import IO, Callable, Concatenate, Iterable, ParamSpec, Sequence, TypeVar

from .paths import Layout, layout
from .record import (
    LogMessage, Mark, MessageLog, Outcome, RunawayLoop, Source, death_lines,
    ending_lines,
)
from .session import new_character_id, recorded_character, recorded_seed
from .transport import LauncherTransport, SocketTransport, Transport
from .wire import (
    JSON, AckNeed, Closed, Hello, Invalid, KeyNeed, LineNeed, MenuNeed,
    MenuRow, Need, Obs, Page, PositionNeed, Row, Stats, TextRow, WireError,
    YnNeed, parse_record,
)

P = ParamSpec("P")
R = TypeVar("R")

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


def status_lines(o: Obs) -> list[str]:
    """The two status lines, laid out as the terminal shows them."""
    if not o.status:
        return []
    s = o.stats

    def n(v: int | None) -> str:
        return "?" if v is None else str(v)
    top = [s.title or "", "St:%s" % (s.strength or "?")]
    for label, v in (("Dx", s.dexterity), ("Co", s.constitution),
                     ("In", s.intelligence), ("Wi", s.wisdom),
                     ("Ch", s.charisma)):
        top.append("%s:%s" % (label, "?" if v is None else v))
    if s.alignment:
        top.append(s.alignment)
    bottom = [s.level or "", "$:%s" % n(s.gold),
              "HP:%s(%s)" % (n(s.hp), n(s.hp_max)),
              "Pw:%s(%s)" % (n(s.pw), n(s.pw_max)), "AC:%s" % n(s.ac)]
    bottom.append("HD:%s" % s.hd if s.xl is None and s.hd is not None
                  else "Xp:%s" % n(s.xl))
    if s.time is not None:
        bottom.append("T:%d" % s.time)
    bottom += [t for t in (s.hunger, s.encumbrance) if t]
    bottom += [c.text for c in o.conditions]
    return [" ".join(t for t in top if t), " ".join(t for t in bottom if t)]


def waiting_line(need: Need | None, closed: bool) -> str:
    """What the game is waiting for, and the call that answers it."""
    if need is None:
        return "[episode closed]" if closed else "[not waiting]"
    if isinstance(need, KeyNeed):
        if need.kind == "command":
            took = {True: "; the last command took time",
                    False: "; the last command took NO time",
                    None: ""}[need.took_time]
            return ("[waiting: a command%s -> game.press('s'), "
                    "game.keys('hjkl'), game.count('s', 10), or a helper]" % took)
        return "[waiting: %s%s -> game.press(key)]" % (
            need.kind, " '%s'" % need.prompt if need.prompt else "")
    if isinstance(need, YnNeed):
        if need.letters is not None:
            return ("[waiting: item prompt '%s' -> game.select(letter) with one "
                    "of %r, or game.cancel()]" % (need.prompt, need.letters))
        return ("[waiting: question '%s' -> game.press(answer)%s, or "
                "game.cancel()]" % (need.prompt, " from %r" % need.choices
                                    if need.choices else ""))
    if isinstance(need, MenuNeed):
        return ("[waiting: menu (pick %s) -> game.menu_rows(), then "
                "game.select('row text or letter'), or game.cancel()]"
                % need.mode)
    if isinstance(need, AckNeed):
        return ("[waiting: --More-- or a text window -> game.text(), then "
                "game.ack(); settle(game) acknowledges until the command "
                "prompt]")
    if isinstance(need, LineNeed):
        return "[waiting: %s '%s' -> game.type('...'), or game.cancel()]" % (
            "extended command" if need.kind == "extcmd" else "a line of text",
            need.prompt)
    return ("[waiting: a map position '%s' -> game.position(x, y), or "
            "game.cancel()]" % need.prompt)


def _recorded(fn: Callable[Concatenate[Game, P], R]) -> Callable[Concatenate[Game, P], R]:
    """Record ``game.last`` for the outermost action call."""

    @functools.wraps(fn)
    def wrapper(self: Game, /, *args: P.args, **kwargs: P.kwargs) -> R:
        outer = self._depth == 0
        if outer:
            self._span = self.mark()
        self._depth += 1
        try:
            return fn(self, *args, **kwargs)
        finally:
            self._depth -= 1
            if outer and self._span is not None:
                self.last = self.since(self._span)
                self._span = None

    return wrapper


class Game:
    """A live game.  Every action blocks until the game waits on the player.

    Besides the latest snapshot (``obs``) a game keeps what happened in
    between: ``log`` holds every message shown, ``last`` is the
    :class:`Outcome` of the most recent action call, and ``mark()`` with
    ``since()`` measures any span of calls.

    ``max_idle`` bounds runaway loops: once that many actions in a row pass
    no game time, the next action raises :class:`RunawayLoop` (``nhsdk run``
    sets 500).  None means no bound.

    When the episode ends, the text the game showed on the way out (the
    tombstone, "Goodbye ...", the score) is added to ``log`` as plain lines
    and kept in ``ending``, if this game was the one that acknowledged it.
    When there was no such text (``q`` or Escape at "Do you want your
    possessions identified?" skips the tombstone), ``ending`` holds the
    messages of the last command instead ("The jackal bites!", "You
    die..."), which name the cause.
    """

    def __init__(self, transport: Transport, timeout: float = DEFAULT_TIMEOUT,
                 max_idle: int | None = None, *, seed: int | None = None,
                 character: str | None = None) -> None:
        self._t = transport
        #: The seed the game was started with, or None for an unseeded game.
        self.seed = seed
        #: An id for this character, new for every new game and kept across
        #: save and restore.  Key state a script keeps between runs on it.
        self.character = character
        self.timeout = timeout
        self.max_idle = max_idle
        self.hello: Hello | None = None
        self._obs: Obs | None = None
        self._closed = False
        self._pages: dict[tuple[int, str], list[Row]] = {}
        self.log = MessageLog()
        self.last: Outcome | None = None
        self._seen_e = 0
        self._time_yes = 0
        self._time_no = 0
        self._actions = 0
        self._idle = 0
        self._runaway = False
        self._depth = 0
        self._span: Mark | None = None
        self._closing: list[str] = []   # text windows since the command prompt
        self._cmd_cursor = 0            # log cursor at the last command prompt
        self._looking = False           # a free look (; or :) is under way
        self.ending: tuple[str, ...] = ()
        self._wait()

    # ------------------------------------------------------------ opening

    @classmethod
    def launch(cls, *, lay: Layout | None = None, save_out: Path | None = None,
               restore_in: Path | None = None,
               transcript: IO[str] | None = None,
               timeout: float = DEFAULT_TIMEOUT,
               max_idle: int | None = None,
               seed: int | None = None,
               turn_cap: int | None = None,
               eval_out: Path | None = None) -> Game:
        """Start a fresh episode owned by this process.

        With ``seed`` the game is reproducible: the same seed and the same
        actions give the same game (see ``doc/nh-sdk/design.md``).  With
        ``turn_cap`` the life ends, alive, after that many turns.  With
        ``eval_out`` the launcher appends the engine's evaluation records to
        that file, labelled with this game's ``character`` id.
        """
        character = new_character_id()
        t = LauncherTransport(lay or layout(), save_out=save_out,
                              restore_in=restore_in, transcript=transcript,
                              seed=seed, turn_cap=turn_cap, eval_out=eval_out,
                              life=None if restore_in is not None
                              else character)
        return cls(t, timeout, max_idle, seed=seed, character=character)

    @classmethod
    def connect(cls, bot: str, *, lay: Layout | None = None,
                timeout: float = DEFAULT_TIMEOUT,
                max_idle: int | None = None) -> Game:
        """Attach to the running session for ``bot`` (see ``nhsdk start``)."""
        lay = lay or layout()
        return cls(SocketTransport(lay.socket(bot)), timeout, max_idle,
                   seed=recorded_seed(lay, bot),
                   character=recorded_character(lay, bot))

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

    @property
    def at_command(self) -> bool:
        """The game is waiting for a command at the ordinary command prompt."""
        need = self.need
        return isinstance(need, KeyNeed) and need.kind == "command"

    def mark(self) -> Mark:
        """Remember the present, to measure an :class:`Outcome` from later."""
        o = self._obs
        return Mark(stats=o.stats if o is not None else Stats.parse({}),
                    hero=o.hero if o is not None else None,
                    log_cursor=self.log.cursor, time_yes=self._time_yes,
                    time_no=self._time_no, actions=self._actions)

    def since(self, mark: Mark) -> Outcome:
        """What happened between ``mark`` and now."""
        o = self._obs
        after = o.stats if o is not None else Stats.parse({})
        took: bool | None = None
        if self._time_yes > mark.time_yes:
            took = True
        elif self._time_no > mark.time_no:
            took = False
        return Outcome(before=mark.stats, after=after, hero_before=mark.hero,
                       hero_after=o.hero if o is not None else None,
                       took_time=took,
                       messages=tuple(self.log.since(mark.log_cursor)),
                       need=self.need, actions=self._actions - mark.actions,
                       closed=self._closed)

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

    def screen(self, full: bool = False) -> str:
        """What a player would see, compactly: messages, map, status, request.

        Map rows carry their ``y`` on the left and a ruler marks every tenth
        ``x``, so coordinates can be read off; blank rows are left out unless
        ``full``.  The last line names what the game is waiting for and the
        call that answers it.  When the game shows a text window (the
        tombstone, a "Things that are here" list) or a menu (the inventory,
        ``^O``'s overview), its text comes just before that line.  When the
        hero stands on something other than floor or corridor (stairs, an
        altar, a fountain, a known trap), an "Under the hero" line names it.  ``obs.rows()`` is the raw 21 x 80 map.
        """
        o = self.obs
        out = [m.text for m in o.messages]
        out.append("   " + "".join(str(x // 10 % 10) if x % 10 == 0 else " "
                                   for x in range(80)).rstrip())
        for y, row in enumerate(o.rows()):
            if full or row.strip():
                out.append(("%2d " % y + row).rstrip())
        out += status_lines(o)
        under = o.under_hero
        if under is not None and under not in (".", "#"):
            out.append("Under the hero: %s  (obs.under_hero; obs.terrain(x, y))"
                       % under)
        if isinstance(self.need, AckNeed) and self.need.pages:
            body = self.text().strip("\n")
            if body.strip():
                out += ["--- text window ---", body, "---"]
        elif isinstance(self.need, MenuNeed) and self.need.pages:
            body = self.text().strip("\n")
            if body.strip():
                out += ["--- menu (pick %s) ---" % self.need.mode, body, "---"]
        out.append(waiting_line(self.need, self._closed))
        return "\n".join(out)

    # ------------------------------------------------------------ actions

    @_recorded
    def act(self, action: JSON) -> Obs:
        """Send one raw wire action for the current request (section 11.2)."""
        need = self._require()
        if self._runaway or (self.max_idle is not None
                             and self._idle >= self.max_idle):
            self._runaway = True
            raise RunawayLoop(
                "%d actions in a row passed no game time; stopping the run. "
                "Last messages: %s" % (self._idle, " / ".join(
                    m.text for m in self.log.last(5)) or "(none)"))
        before = self._obs.stats.time if self._obs is not None else None
        yes = self._time_yes
        if (isinstance(need, KeyNeed) and need.kind == "command"
                and action.get("key") in (ord(";"), ord(":"))):
            self._looking = True
        if isinstance(need, AckNeed) and action.get("ack") is True:
            rows = self._pages.get((need.id, need.content))
            if rows:
                self._closing.append("\n".join(r.text for r in rows))
        self._t.send({"v": 1, "type": "act", "id": need.id, "action": action})
        self._actions += 1
        try:
            while True:
                rec = self._recv()
                if isinstance(rec, Invalid):
                    raise InvalidAction(rec.code, action)
                if isinstance(rec, Obs):
                    self._wait(first=rec)
                    return self.obs
                if isinstance(rec, Closed):
                    return self.obs
        finally:
            after = self._obs.stats.time if self._obs is not None else None
            if self._time_yes > yes or (before is not None and after is not None
                                        and after != before):
                self._idle = 0
            else:
                self._idle += 1

    @_recorded
    def press(self, key: str | int) -> Obs:
        """Press one key: a command, a direction, a yes/no answer, or Escape.

        The key answers whatever the game is asking.  At a yes/no prompt it is
        the answer, so a ``y`` meant as a diagonal move says yes to a
        "Really attack?" that opened unexpectedly.  Check ``game.need``, or
        use ``keys(..., stop_at_prompt=True)``.
        """
        need = self._require()
        b = key_byte(key)
        if isinstance(need, YnNeed):
            return self.act({"yn": b})
        return self.act({"key": b})

    @_recorded
    def keys(self, keys: str | Iterable[str | int],
             stop_at_prompt: bool = False) -> Obs:
        """Press several keys in order, each answering whatever is asked next.

        With ``stop_at_prompt=True`` the call stops, without sending, before a
        key would go to a yes/no, menu, line, position or ``--More--``
        request that opened during the call, so ``keys("yyyy",
        stop_at_prompt=True)`` walks but never says yes to a surprise
        question.  ``game.last.need`` shows where it stopped.
        """
        first = True
        for k in keys:
            if self.closed:
                break
            if (stop_at_prompt and not first
                    and not isinstance(self.need, KeyNeed)):
                break
            self.press(k)
            first = False
        return self.obs

    @_recorded
    def type(self, text: str) -> Obs:
        """Answer a line or extended-command prompt."""
        need = self._require()
        if not isinstance(need, LineNeed):
            raise InvalidAction("kind", {"text": text})
        return self.act({"text": text})

    @_recorded
    def count(self, key: str | int, n: int) -> Obs:
        """Do something ``n`` times, or answer a counted prompt.

        At the command prompt this is the game's count prefix:
        ``game.count("s", 20)`` types ``20s`` and searches up to 20 turns;
        the game stops early when something interrupts it (``game.last``
        says what).  At a yes/no prompt that offers a count, such as how
        many to drop, it answers with that count.
        """
        need = self._require()
        if isinstance(need, YnNeed):
            return self.act({"yn": key_byte(key), "count": n})
        if isinstance(need, KeyNeed) and need.kind == "command":
            if n < 1:
                raise ValueError("a count is at least 1: %r" % n)
            k = chr(key_byte(key))
            return self.keys(str(n) + k)
        raise InvalidAction("kind", {"count": n})

    @_recorded
    def select(self, rows: Iterable[MenuRow | int | str] | str,
               count: int = -1) -> Obs:
        """Commit the final selection for the current menu. ``[]`` selects nothing.

        Name each row by the row itself, its row id, its item letter
        (``"a"``), or its text (``"Valkyrie"``, ``"no, just start play"``); a
        single string names one row.  At an item prompt such as "What do you
        want to eat? [de or ?*]" pass one offered letter (``need.letters``).  Text is case-insensitive and ignores a
        leading article.  Each name must pick exactly one selectable row, or
        :class:`ChoiceError` lists the rows and nothing is sent.
        """
        need = self._require()
        if isinstance(need, YnNeed) and need.letters is not None:
            return self._select_letter(need, rows)
        if not isinstance(need, MenuNeed):
            raise InvalidAction("kind", {"menu": None})
        menu = self.menu_rows()
        wants = [rows] if isinstance(rows, str) else list(rows)
        ids = [pick_row(menu, w).r for w in wants]
        return self.act({"menu": need.menu, "commit": [[r, count] for r in ids]})

    def _select_letter(self, need: YnNeed,
                       rows: Iterable[MenuRow | int | str] | str) -> Obs:
        """``select`` at an item prompt: one offered letter, pressed."""
        wants = [rows] if isinstance(rows, str) else list(rows)
        offered = need.letters or ""
        listed = ["%s" % c for c in offered]
        if len(wants) != 1 or not isinstance(wants[0], str) or len(wants[0]) != 1:
            raise ChoiceError(
                "an item prompt takes one item letter (it shows no item "
                "names; 'i' lists the inventory, '?' the candidates)", listed)
        if wants[0] not in offered:
            raise ChoiceError("%r is not offered by %r" % (wants[0], need.prompt),
                              listed)
        return self.press(wants[0])

    @_recorded
    def position(self, x: int, y: int) -> Obs:
        """Answer a position request with a map square."""
        return self.act({"position": [x, y], "mod": 0})

    @_recorded
    def ack(self) -> Obs:
        """Acknowledge a text display (``--More--``, a text window)."""
        self.pages()
        return self.act({"ack": True})

    @_recorded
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
            raise GameOver("the episode has closed" + (
                ": " + " / ".join(self.ending) if self.ending else ""))
        return need

    def _recv(self) -> Hello | Obs | Page | Invalid | Closed:
        raw = self._t.recv(self.timeout)
        if raw is None:
            if not self._closed:
                self._end()
            self._closed = True
            return Closed()
        rec = parse_record(raw)
        if isinstance(rec, Closed):
            if not self._closed:
                self._end()
            self._closed = True
        elif isinstance(rec, Hello):
            self.hello = rec
        return rec if rec is not None else self._recv()

    def _end(self) -> None:
        """The episode closed: log the text it showed on the way out.

        That is the last text window acknowledged: the tombstone and
        "Goodbye" share one.  Earlier ones (attributes, conduct, overview)
        were answers to the end-of-game questions and stay out of the log.
        """
        shown = [w for w in self._closing if w.strip()]
        lines = ending_lines(shown[-1:])
        turn = self._obs.stats.time if self._obs is not None else None
        if not lines:
            # no tombstone (q or Escape at the death questions): the last
            # command's messages are the only record of the cause
            self.ending = tuple(death_lines(
                [m.text for m in self.log.since(self._cmd_cursor)]))
            return
        for line in lines:
            self.log.add(line, turn, "ending")
        self.ending = tuple(lines)

    def _observe(self, o: Obs) -> None:
        """Keep the messages and the time-taken answer of every snapshot."""
        turn = o.stats.time
        need = o.need
        source: Source = ("look" if self._looking
                          else "prompt" if isinstance(need, PositionNeed)
                          else "game")
        for m in o.messages:
            if m.e > self._seen_e:
                self._seen_e = m.e
                self.log.add(m.text, turn, source)
        if isinstance(need, KeyNeed) and need.kind == "command":
            self._closing = []
            self._looking = False
            self._cmd_cursor = self.log.cursor
        if isinstance(need, KeyNeed) and need.took_time is not None:
            if need.took_time:
                self._time_yes += 1
            else:
                self._time_no += 1

    def _wait(self, first: Obs | None = None) -> None:
        """Read until the game waits on the player or the episode closes."""
        rec: Hello | Obs | Page | Invalid | Closed | None = first
        while True:
            if rec is None:
                rec = self._recv()
            if isinstance(rec, Obs):
                self._obs = rec
                self._observe(rec)
                if rec.need is not None:
                    return
            elif isinstance(rec, Closed):
                return
            rec = None


__all__ = ["Game", "GameOver", "InvalidAction", "ChoiceError", "pick_row",
           "key_byte", "ESC", "TextRow", "LogMessage", "Mark", "MessageLog",
           "Outcome", "RunawayLoop"]
