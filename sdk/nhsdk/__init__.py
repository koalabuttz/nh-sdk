"""NH-SDK: NetHack for coding agents.

The raw tier is :class:`Game`: read the screen, press keys, answer prompts.
It also keeps what happened: ``game.log`` (every message) and ``game.last``
(the :class:`Outcome` of the last action).

The helper tier (``settle``, ``travel``, ``travel_to``, ``look``, ``here``,
``inventory``)
is a few raw calls each, returns a :class:`Result` that says why it stopped,
and decides nothing.
"""

from .game import ESC, ChoiceError, Game, GameOver, InvalidAction, key_byte, pick_row
from .helpers import (
    OverviewResult, Reason, Result, ShopResult, finish, here, inventory, look,
    overview, settle, shop_bill, travel, travel_to,
)
from .overview import (
    BranchLink, Overview, OverviewLevel, OverviewSection, parse_overview,
)
from .shop import BillItem, ShopInfo
from .record import LogMessage, Mark, MessageLog, Outcome, RunawayLoop, Source
from .wire import (
    BLANK, MAP_H, MAP_W, AckNeed, Cell, Conditions, Encumbrance, Fact, Hunger, KeyNeed,
    LineNeed,
    MenuNeed, MenuRow, Message, Need, Obs, PositionNeed, Row, Stats,
    StatusValue, TextRow, Window, YnNeed,
)

__all__ = [
    "ESC", "ChoiceError", "Game", "GameOver", "InvalidAction", "key_byte",
    "pick_row",
    "Reason", "Result", "here", "inventory", "look", "settle", "travel",
    "travel_to", "finish", "overview", "shop_bill", "OverviewResult",
    "ShopResult", "BranchLink", "Overview", "OverviewLevel", "OverviewSection",
    "parse_overview", "BillItem", "ShopInfo", "Conditions",
    "LogMessage", "Mark", "MessageLog", "Outcome", "RunawayLoop", "Source",
    "BLANK", "MAP_H", "MAP_W", "AckNeed", "Cell", "Encumbrance", "Fact", "Hunger",
    "KeyNeed", "LineNeed", "MenuNeed", "MenuRow", "Message", "Need", "Obs",
    "PositionNeed", "Row", "Stats", "StatusValue", "TextRow", "Window",
    "YnNeed",
]
