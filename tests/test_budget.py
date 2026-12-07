import json
from datetime import datetime, timezone

import pytest

from muso.budget import (
    BudgetExceededError,
    BudgetLimits,
    UsageBudget,
    UsageBudgetError,
    estimate_input_tokens,
)


def clock_for(day):
    return lambda: datetime.fromisoformat(day).replace(tzinfo=timezone.utc)


def test_budget_reserves_and_records_only_numeric_usage(tmp_path):
    ledger = tmp_path / "usage.json"
    budget = UsageBudget(
        ledger,
        limits=BudgetLimits(3, 500, 200, 100),
        clock=clock_for("2026-12-07T12:00:00"),
    )
    reservation = budget.reserve(
        "gemini", "system secret should not persist", "private prompt should not persist", 64
    )
    budget.record_result(reservation, input_tokens=17, output_tokens=9)

    raw = ledger.read_text()
    snapshot = budget.snapshot()
    assert "private prompt" not in raw
    assert "system secret" not in raw
    assert "secret" not in raw
    assert snapshot["totals"]["calls"] == 1
    assert snapshot["totals"]["reported_input_tokens"] == 17
    assert snapshot["totals"]["reported_output_tokens"] == 9
    assert snapshot["providers"]["gemini"]["calls"] == 1


def test_budget_is_shared_across_providers(tmp_path):
    budget = UsageBudget(
        tmp_path / "usage.json",
        limits=BudgetLimits(2, 500, 100, 80),
        clock=clock_for("2026-12-07T12:00:00"),
    )
    budget.reserve("gemini", "s", "one", 40)
    budget.reserve("groq", "s", "two", 40)
    with pytest.raises(BudgetExceededError, match="máximo de 2 chamadas"):
        budget.reserve("gemini", "s", "three", 1)


def test_budget_blocks_when_daily_output_reservation_would_exceed_limit(tmp_path):
    budget = UsageBudget(
        tmp_path / "usage.json",
        limits=BudgetLimits(10, 500, 100, 80),
        clock=clock_for("2026-12-07T12:00:00"),
    )
    budget.reserve("gemini", "s", "one", 60)
    with pytest.raises(BudgetExceededError, match="tokens de saída"):
        budget.reserve("groq", "s", "two", 50)


def test_budget_blocks_when_input_estimate_would_exceed_limit(tmp_path):
    budget = UsageBudget(
        tmp_path / "usage.json",
        limits=BudgetLimits(10, 20, 100, 80),
        clock=clock_for("2026-12-07T12:00:00"),
    )
    with pytest.raises(BudgetExceededError, match="tokens de entrada"):
        budget.reserve("gemini", "s" * 30, "u", 1)


def test_budget_blocks_oversized_single_call_before_writing(tmp_path):
    ledger = tmp_path / "usage.json"
    budget = UsageBudget(
        ledger,
        limits=BudgetLimits(10, 500, 100, 20),
        clock=clock_for("2026-12-07T12:00:00"),
    )
    with pytest.raises(BudgetExceededError, match="limite por chamada"):
        budget.reserve("gemini", "s", "u", 21)
    assert not ledger.exists()


def test_budget_keeps_failed_calls_reserved(tmp_path):
    budget = UsageBudget(
        tmp_path / "usage.json",
        limits=BudgetLimits(10, 500, 100, 80),
        clock=clock_for("2026-12-07T12:00:00"),
    )
    reservation = budget.reserve("gemini", "s", "u", 40)
    budget.record_failure(reservation)
    snapshot = budget.snapshot()
    assert snapshot["totals"]["calls"] == 1
    assert snapshot["totals"]["failed_calls"] == 1
    assert snapshot["totals"]["reserved_output_tokens"] == 40


def test_budget_resets_by_utc_day(tmp_path):
    current = [datetime(2026, 12, 7, 23, 59, tzinfo=timezone.utc)]
    budget = UsageBudget(
        tmp_path / "usage.json",
        limits=BudgetLimits(1, 500, 100, 80),
        clock=lambda: current[0],
    )
    budget.reserve("gemini", "s", "u", 80)
    current[0] = datetime(2026, 12, 8, 0, 1, tzinfo=timezone.utc)
    assert budget.snapshot()["totals"]["calls"] == 0
    budget.reserve("gemini", "s", "u", 80)


def test_budget_fails_closed_on_corrupted_ledger(tmp_path):
    ledger = tmp_path / "usage.json"
    ledger.write_text("{bad", encoding="utf-8")
    budget = UsageBudget(ledger, clock=clock_for("2026-12-07T12:00:00"))
    with pytest.raises(UsageBudgetError, match="chamada bloqueada"):
        budget.reserve("gemini", "s", "u", 1)


def test_budget_rejects_invalid_limits():
    with pytest.raises(ValueError, match="inteiro positivo"):
        BudgetLimits(calls_per_day=0)


def test_estimated_input_tokens_are_nonzero_and_no_prompt_is_saved(tmp_path):
    budget = UsageBudget(
        tmp_path / "usage.json",
        clock=clock_for("2026-12-07T12:00:00"),
    )
    reservation = budget.reserve("gemini", "olá", "mundo", 10)
    assert estimate_input_tokens("olá", "mundo") > 0
    assert reservation.provider == "gemini"
    assert "olá" not in (tmp_path / "usage.json").read_text()
