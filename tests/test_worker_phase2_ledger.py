import json
from datetime import datetime, timezone
from pathlib import Path

from muso.budget import BudgetLimits, UsageBudget
from muso.worker_phase2 import reserve_phase2_provider_call

ROOT = Path(__file__).resolve().parents[1]


def test_preexisting_empty_repository_ledger_is_accepted_and_reserved(tmp_path):
    fixture = ROOT / "data" / "usage.json"
    initial = json.loads(fixture.read_text(encoding="utf-8"))
    assert initial == {"version": 1, "days": {}}

    ledger = tmp_path / "data" / "usage.json"
    ledger.parent.mkdir(parents=True)
    ledger.write_text(fixture.read_text(encoding="utf-8"), encoding="utf-8")
    assert ledger.is_file()

    budget = UsageBudget(
        ledger,
        limits=BudgetLimits(10, 12_000, 2_048, 512),
        clock=lambda: datetime(2026, 12, 12, 12, 0, tzinfo=timezone.utc),
    )
    reservation = reserve_phase2_provider_call(
        budget, provider="groq", system_prompt="Teste offline sintético.",
        user_prompt="Validar ledger preexistente.", max_output_tokens=32,
    )

    assert reservation.provider == "groq"
    assert ledger.is_file()
    persisted = json.loads(ledger.read_text(encoding="utf-8"))
    day = persisted["days"]["2026-12-12"]["providers"]["groq"]
    assert day["calls"] == 1
    assert day["reserved_output_tokens"] == 32
    assert fixture.read_text(encoding="utf-8") == '{"version": 1, "days": {}}\n'
