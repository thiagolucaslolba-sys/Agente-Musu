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


def test_ask_dry_run_needs_no_credentials_and_does_not_call_provider(
    monkeypatch, tmp_path, capsys
):
    ledger = tmp_path / "usage.json"
    monkeypatch.setenv("MUSO_USAGE_FILE", str(ledger))
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("MUSO_GROQ_ENABLED", raising=False)
    monkeypatch.setattr(
        "muso.cli._provider_from_name",
        lambda _name: pytest.fail("dry-run não deve instanciar o provedor"),
    )

    result = main(["ask", "verifique o orçamento", "--provider", "groq", "--dry-run"])

    output = capsys.readouterr().out
    assert result == 0
    assert "DRY-RUN" in output
    assert "Entrada estimada:" in output
    assert "nenhuma chamada de rede" in output
    assert not ledger.exists()


def test_plan_dry_run_never_enqueues_even_when_requested(
    monkeypatch, tmp_path, capsys
):
    ledger = tmp_path / "usage.json"
    queue_file = tmp_path / "queue.json"
    monkeypatch.setenv("MUSO_USAGE_FILE", str(ledger))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(queue_file))
    monkeypatch.setattr(
        "muso.cli._provider_from_name",
        lambda _name: pytest.fail("dry-run não deve instanciar o provedor"),
    )

    result = main([
        "plan",
        "planejar uma melhoria segura",
        "--provider",
        "gemini",
        "--dry-run",
        "--enqueue",
    ])

    output = capsys.readouterr().out
    assert result == 0
    assert "não tem efeito no dry-run" in output
    assert not ledger.exists()
    assert not queue_file.exists()


def test_dry_run_reports_blocked_budget_without_writing_ledger(
    monkeypatch, tmp_path, capsys
):
    ledger = tmp_path / "usage.json"
    monkeypatch.setenv("MUSO_USAGE_FILE", str(ledger))
    monkeypatch.setenv("MUSO_MAX_INPUT_TOKENS_PER_DAY", "1")
    monkeypatch.setattr(
        "muso.cli._provider_from_name",
        lambda _name: pytest.fail("dry-run não deve instanciar o provedor"),
    )

    result = main(["ask", "prompt maior que um token", "--dry-run"])

    output = capsys.readouterr().out
    assert result == 2
    assert "BLOQUEADO" in output
    assert "tokens de entrada" in output
    assert not ledger.exists()


def test_budget_preview_allows_exact_limits_and_blocks_one_over(tmp_path):
    from muso.budget import estimate_input_tokens

    system = "system"
    user = "prompt"
    estimated = estimate_input_tokens(system, user)
    budget = UsageBudget(
        tmp_path / "usage.json",
        limits=BudgetLimits(
            calls_per_day=1,
            input_tokens_per_day=estimated,
            output_tokens_per_day=8,
            output_tokens_per_call=8,
        ),
        clock=lambda: datetime.now(timezone.utc),
    )

    exact = budget.preview("gemini", system, user, 8)
    assert exact["allowed"] is True
    assert exact["estimated_input_tokens"] == estimated

    over_input = UsageBudget(
        tmp_path / "other-usage.json",
        limits=BudgetLimits(1, estimated - 1, 8, 8),
        clock=lambda: datetime.now(timezone.utc),
    )
    blocked = over_input.preview("gemini", system, user, 8)
    assert blocked["allowed"] is False
    assert "tokens de entrada" in blocked["reason"]


def test_dry_run_handles_corrupted_usage_file_without_traceback(
    monkeypatch, tmp_path, capsys
):
    ledger = tmp_path / "usage.json"
    ledger.write_text("{invalid json", encoding="utf-8")
    monkeypatch.setenv("MUSO_USAGE_FILE", str(ledger))
    monkeypatch.setattr(
        "muso.cli._provider_from_name",
        lambda _name: pytest.fail("dry-run não deve instanciar o provedor"),
    )

    with pytest.raises(SystemExit) as exc:
        main(["ask", "verificar", "--dry-run"])

    captured = capsys.readouterr()
    assert exc.value.code == 2
    assert "Arquivo local de orçamento inválido" in captured.err
    assert "Traceback" not in captured.err
    assert ledger.read_text(encoding="utf-8") == "{invalid json"



def test_dry_run_shows_blocked_summary_when_output_exceeds_per_call_limit(
    monkeypatch, tmp_path, capsys
):
    ledger = tmp_path / "usage.json"
    monkeypatch.setenv("MUSO_USAGE_FILE", str(ledger))
    monkeypatch.setattr(
        "muso.cli._provider_from_name",
        lambda _name: pytest.fail("dry-run não deve instanciar o provedor"),
    )

    result = main([
        "ask",
        "solicitação",
        "--dry-run",
        "--max-output-tokens",
        "1000",
    ])

    output = capsys.readouterr().out
    assert result == 2
    assert "DRY-RUN" in output
    assert "BLOQUEADO" in output
    assert "limite por chamada" in output
    assert not ledger.exists()


def test_preview_does_not_change_existing_usage_ledger(tmp_path):
    ledger = tmp_path / "usage.json"
    budget = UsageBudget(
        ledger,
        limits=BudgetLimits(10, 12000, 2048, 512),
        clock=lambda: datetime.now(timezone.utc),
    )
    reservation = budget.reserve("gemini", "system", "first request", 40)
    budget.record_result(reservation, input_tokens=8, output_tokens=12)
    before = ledger.read_bytes()

    preview = budget.preview("gemini", "system", "next request", 32)

    assert preview["allowed"] is True
    assert preview["snapshot"]["totals"]["calls"] == 1
    assert preview["snapshot"]["totals"]["effective_output_tokens"] == 40
    assert ledger.read_bytes() == before


def test_preview_blocks_when_daily_call_limit_is_already_reached(tmp_path):
    ledger = tmp_path / "usage.json"
    budget = UsageBudget(
        ledger,
        limits=BudgetLimits(1, 100, 100, 20),
        clock=lambda: datetime.now(timezone.utc),
    )
    budget.reserve("gemini", "s", "u", 1)

    preview = budget.preview("gemini", "s", "next", 1)

    assert preview["allowed"] is False
    assert "máximo de 1 chamadas" in preview["reason"]


def test_preview_blocks_one_token_over_daily_output_limit(tmp_path):
    budget = UsageBudget(
        tmp_path / "usage.json",
        limits=BudgetLimits(10, 100, 8, 10),
        clock=lambda: datetime.now(timezone.utc),
    )

    preview = budget.preview("gemini", "s", "u", 9)

    assert preview["allowed"] is False
    assert "tokens de saída" in preview["reason"]


def test_dry_run_rejects_non_positive_output_limit_without_provider_or_write(
    monkeypatch, tmp_path, capsys
):
    ledger = tmp_path / "usage.json"
    monkeypatch.setenv("MUSO_USAGE_FILE", str(ledger))
    monkeypatch.setattr(
        "muso.cli._provider_from_name",
        lambda _name: pytest.fail("dry-run não deve instanciar o provedor"),
    )

    with pytest.raises(SystemExit) as exc:
        main(["ask", "prompt", "--dry-run", "--max-output-tokens", "0"])

    captured = capsys.readouterr()
    assert exc.value.code == 2
    assert "max_output_tokens deve ficar entre 1 e 8192" in captured.err
    assert not ledger.exists()



def test_budget_warns_when_daily_usage_reaches_80_percent(
    monkeypatch, tmp_path, capsys
):
    ledger = tmp_path / "usage.json"
    monkeypatch.setenv("MUSO_USAGE_FILE", str(ledger))
    monkeypatch.setenv("MUSO_MAX_CALLS_PER_DAY", "10")
    monkeypatch.setenv("MUSO_MAX_INPUT_TOKENS_PER_DAY", "100")
    monkeypatch.setenv("MUSO_MAX_OUTPUT_TOKENS_PER_DAY", "100")
    monkeypatch.setenv("MUSO_MAX_OUTPUT_TOKENS_PER_CALL", "10")

    budget = UsageBudget(
        ledger,
        limits=BudgetLimits(10, 100, 100, 10),
    )
    for _ in range(8):
        budget.reserve("gemini", "s" * 15, "u" * 15, 10)

    result = main(["budget"])

    output = capsys.readouterr().out
    assert result == 0
    assert "AVISO: chamadas: 8/10 (80%)" in output
    assert "AVISO: tokens de entrada: 80/100 (80%)" in output
    assert "AVISO: tokens de saída: 80/100 (80%)" in output


def test_budget_does_not_warn_below_80_percent_daily_usage(
    monkeypatch, tmp_path, capsys
):
    ledger = tmp_path / "usage.json"
    monkeypatch.setenv("MUSO_USAGE_FILE", str(ledger))
    monkeypatch.setenv("MUSO_MAX_CALLS_PER_DAY", "100")
    monkeypatch.setenv("MUSO_MAX_INPUT_TOKENS_PER_DAY", "1000")
    monkeypatch.setenv("MUSO_MAX_OUTPUT_TOKENS_PER_DAY", "1000")
    monkeypatch.setenv("MUSO_MAX_OUTPUT_TOKENS_PER_CALL", "10")

    budget = UsageBudget(
        ledger,
        limits=BudgetLimits(100, 1000, 1000, 10),
    )
    for _ in range(79):
        budget.reserve("gemini", "s" * 15, "u" * 15, 10)

    result = main(["budget"])

    output = capsys.readouterr().out
    assert result == 0
    assert "AVISO:" not in output



def test_budget_command_does_not_modify_usage_ledger(
    monkeypatch, tmp_path, capsys
):
    ledger = tmp_path / "usage.json"
    budget = UsageBudget(
        ledger,
        limits=BudgetLimits(10, 100, 100, 10),
    )
    reservation = budget.reserve("gemini", "system", "initial request", 10)
    budget.record_result(reservation, input_tokens=8, output_tokens=4)
    before = ledger.read_bytes()
    monkeypatch.setenv("MUSO_USAGE_FILE", str(ledger))

    result = main(["budget"])

    output = capsys.readouterr().out
    assert result == 0
    assert "Orçamento diário UTC" in output
    assert ledger.read_bytes() == before
