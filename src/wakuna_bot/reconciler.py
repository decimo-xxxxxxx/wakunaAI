from __future__ import annotations

from calendar import monthrange
from dataclasses import dataclass
from datetime import date, datetime, timezone
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from wakuna_bot.db.repository import Repository
from wakuna_bot.models import EventPhase, EventWindow


@dataclass(slots=True)
class ActivityCounters:
    response_count: int
    vote_count: int


def current_year_month(today: date) -> str:
    return today.strftime("%Y-%m")


def choose_monthly_phase(today: date) -> EventWindow:
    _, last_day = monthrange(today.year, today.month)
    if today.day <= 15:
        return EventWindow(
            year_month=current_year_month(today),
            phase=EventPhase.H1,
            window_start_day=1,
            window_end_day=15,
        )
    return EventWindow(
        year_month=current_year_month(today),
        phase=EventPhase.H2,
        window_start_day=16,
        window_end_day=last_day,
    )


def should_create_retry_h2(today: date, counters: ActivityCounters) -> bool:
    if today.day < 15:
        return False
    return (counters.response_count + counters.vote_count) == 0


def generate_candidate_slots(today: date, start_day: int, end_day: int, count: int) -> list[datetime]:
    preferred_weekdays = {4, 5, 6}
    year = today.year
    month = today.month

    preferred: list[datetime] = []
    fallback: list[datetime] = []
    for day in range(start_day, end_day + 1):
        dt = datetime(year, month, day, 21, 0, tzinfo=timezone.utc)
        if dt.weekday() in preferred_weekdays:
            preferred.append(dt)
        else:
            fallback.append(dt)
    result = preferred[:count]
    if len(result) < count:
        result.extend(fallback[: count - len(result)])
    return sorted(result)


class Reconciler:
    def __init__(self, repo: Repository, channel_id: int, slot_count: int = 3) -> None:
        self.repo = repo
        self.channel_id = channel_id
        self.slot_count = slot_count

    def run_once(self, now: datetime | None = None) -> None:
        now = now or datetime.now(timezone.utc)
        today = now.date()
        phase_window = choose_monthly_phase(today)
        self.repo.keep_alive()
        self.ensure_monthly_proposal(today, phase_window)
        self.ensure_retry_h2(today)

    def ensure_monthly_proposal(self, today: date, window: EventWindow) -> int | None:
        game_id = self.repo.choose_game_id()
        deadline_at = datetime(today.year, today.month, window.window_end_day, 12, 0, tzinfo=timezone.utc)
        event_id = self.repo.ensure_monthly_event(
            year_month=window.year_month,
            phase=window.phase,
            game_id=game_id,
            channel_id=self.channel_id,
            start_day=window.window_start_day,
            end_day=window.window_end_day,
            deadline_at=deadline_at,
        )
        if event_id is None:
            return None
        slots = generate_candidate_slots(today, window.window_start_day, window.window_end_day, self.slot_count)
        self.repo.create_slots(event_id, slots)
        return event_id

    def ensure_retry_h2(self, today: date) -> int | None:
        ym = current_year_month(today)
        activity = self.repo.find_h1_activity(ym)
        if not activity:
            return None
        counters = ActivityCounters(response_count=activity[0], vote_count=activity[1])
        if not should_create_retry_h2(today, counters):
            return None
        game_id = self.repo.choose_game_id()
        _, last_day = monthrange(today.year, today.month)
        deadline_at = datetime(today.year, today.month, last_day, 12, 0, tzinfo=timezone.utc)
        event_id = self.repo.ensure_monthly_event(
            year_month=ym,
            phase=EventPhase.H2,
            game_id=game_id,
            channel_id=self.channel_id,
            start_day=16,
            end_day=last_day,
            deadline_at=deadline_at,
        )
        if event_id is None:
            return None
        slots = generate_candidate_slots(today, 16, last_day, self.slot_count)
        self.repo.create_slots(event_id, slots)
        return event_id
