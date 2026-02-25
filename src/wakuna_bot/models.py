from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class Intent(str, Enum):
    HELP = "HELP"
    THIS_MONTH_CONTENT = "THIS_MONTH_CONTENT"
    THIS_MONTH_PARTICIPANTS = "THIS_MONTH_PARTICIPANTS"
    THIS_MONTH_SLOTS = "THIS_MONTH_SLOTS"
    GAME_DESC = "GAME_DESC"
    UNKNOWN = "UNKNOWN"


class EventPhase(str, Enum):
    H1 = "H1"
    H2 = "H2"
    DM = "DM"


class EventMode(str, Enum):
    MONTHLY = "MONTHLY"
    FIXED = "FIXED"


class EventStatus(str, Enum):
    PROPOSED = "PROPOSED"
    CONFIRMED = "CONFIRMED"
    CLOSED = "CLOSED"


@dataclass(slots=True)
class EventWindow:
    year_month: str
    phase: EventPhase
    window_start_day: int
    window_end_day: int


@dataclass(slots=True)
class DueEvent:
    event_id: int
    mode: EventMode
    deadline_at: datetime


@dataclass(slots=True)
class EventSlot:
    slot_id: int
    slot_index: int
    starts_at: datetime


@dataclass(slots=True)
class EventSummary:
    event_id: int
    year_month: str
    phase: EventPhase
    mode: EventMode
    status: EventStatus
    game_name: str
    deadline_at: datetime
