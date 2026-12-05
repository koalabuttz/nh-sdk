"""NH-SDK: NetHack for coding agents.

The raw tier is :class:`Game`: read the screen, press keys, answer prompts.
It also keeps what happened: ``game.log`` (every message) and ``game.last``
(the :class:`Outcome` of the last action).
"""

from .game import ESC, ChoiceError, Game, GameOver, InvalidAction, key_byte, pick_row
from .record import LogMessage, Mark, MessageLog, Outcome, RunawayLoop
from .wire import (
    BLANK, MAP_H, MAP_W, AckNeed, Cell, Encumbrance, Fact, Hunger, KeyNeed,
    LineNeed,
    MenuNeed, MenuRow, Message, Need, Obs, PositionNeed, Row, Stats,
    StatusValue, TextRow, Window, YnNeed,
)

__all__ = [
    "ESC", "ChoiceError", "Game", "GameOver", "InvalidAction", "key_byte",
    "pick_row",
    "LogMessage", "Mark", "MessageLog", "Outcome", "RunawayLoop",
    "BLANK", "MAP_H", "MAP_W", "AckNeed", "Cell", "Encumbrance", "Fact", "Hunger",
    "KeyNeed", "LineNeed", "MenuNeed", "MenuRow", "Message", "Need", "Obs",
    "PositionNeed", "Row", "Stats", "StatusValue", "TextRow", "Window",
    "YnNeed",
]
