from datetime import date

from wakuna_bot.models import EventPhase
from wakuna_bot.reconciler import ActivityCounters, choose_monthly_phase, generate_candidate_slots, should_create_retry_h2


def test_choose_h1_phase() -> None:
    window = choose_monthly_phase(date(2026, 2, 10))
    assert window.phase == EventPhase.H1
    assert window.window_start_day == 1
    assert window.window_end_day == 15


def test_choose_h2_phase() -> None:
    window = choose_monthly_phase(date(2026, 2, 20))
    assert window.phase == EventPhase.H2
    assert window.window_start_day == 16


def test_retry_h2_only_when_no_activity() -> None:
    assert should_create_retry_h2(date(2026, 2, 16), ActivityCounters(0, 0))
    assert not should_create_retry_h2(date(2026, 2, 16), ActivityCounters(1, 0))


def test_generate_candidate_slots_count() -> None:
    slots = generate_candidate_slots(date(2026, 2, 10), 1, 15, 3)
    assert len(slots) == 3
