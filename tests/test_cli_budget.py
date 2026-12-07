from datetime import datetime, timezone

import pytest

from muso.budget import BudgetLimits, UsageBudget
from muso.cli import main
from muso.providers import GenerationResult


class FakeProvider:
    name = "gemini"

    def __init__(self):
        self.called = False

    def generate(self, request):
        self.called = True
        return GenerationResult(
            provider="gemini",
            model="fake",
            text="ok",
            input_tokens=11,
            output_tokens=4,
        )


def test_cli_budget_command_shows_limits_and_usage(monkeypatch, tmp_path, capsys):
    ledger = tmp_path / "usage.json"
    budget = UsageBudget(
        ledger,
        limits=BudgetLimits(),
        clock=lambda: datetime.now(timezone.utc),
    )
    reservation = budget.reserve("gemini", "system", "synthetic", 16)
    budget.record_result(reservation, input_tokens=5, output_tokens=3)
    monkeypatch.setenv("MUSO_USAGE_FILE", str(ledger))

    result = main(["budget"])
    output = capsys.readouterr().out
    assert result == 0
    assert "Chamadas: 1/10" in output
    assert "gemini: 1 chamadas" in output


def test_cli_blocks_before_provider_call_when_daily_budget_is_spent(
    monkeypatch, tmp_path, capsys
):
    ledger = tmp_path / "usage.json"
    monkeypatch.setenv("MUSO_USAGE_FILE", str(ledger))
    monkeypatch.setenv("MUSO_MAX_OUTPUT_TOKENS_PER_CALL", "64")
    monkeypatch.setenv("MUSO_MAX_OUTPUT_TOKENS_PER_DAY", "64")

    budget = UsageBudget(
        ledger,
        limits=BudgetLimits(10, 12000, 64, 64),
    )
    budget.reserve("gemini", "some system", "first call", 64)
    provider = FakeProvider()
    monkeypatch.setattr("muso.cli._provider_from_name", lambda _name: provider)

    with pytest.raises(SystemExit) as exc:
        main([
            "ask",
            "second call",
            "--provider",
            "gemini",
            "--max-output-tokens",
            "1",
        ])

    assert exc.value.code == 2
    assert not provider.called
    assert "Orçamento diário de tokens de saída atingido" in capsys.readouterr().err
