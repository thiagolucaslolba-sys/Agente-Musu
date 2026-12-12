import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from muso.budget import (
    BudgetExceededError,
    BudgetLimits,
    UsageBudget,
    UsageBudgetError,
)
from muso.execution import (
    CodeExecutionDisabledError,
    CodeExecutionGate,
    GeneratedCodeArtifact,
)
from muso.providers.gemini import API_URL as GEMINI_API_URL
from muso.providers.groq import API_URL as GROQ_API_URL
from muso.worker_phase2 import reserve_phase2_provider_call


ROOT = Path(__file__).resolve().parents[1]


def _clock():
    return lambda: datetime(2026, 12, 12, 12, 0, tzinfo=timezone.utc)


def _existing_ledger(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"version": 1, "days": {}}), encoding="utf-8")


def _budget(path: Path, *, calls_per_day=10):
    return UsageBudget(
        path,
        limits=BudgetLimits(
            calls_per_day=calls_per_day,
            input_tokens_per_day=12_000,
            output_tokens_per_day=2_048,
            output_tokens_per_call=512,
        ),
        clock=_clock(),
    )


def _reserve(budget, provider):
    return reserve_phase2_provider_call(
        budget,
        provider=provider,
        system_prompt="Revisão de contrato sintética.",
        user_prompt="Amostra artificial sem dados privados.",
        max_output_tokens=32,
    )


def test_phase2_spec_defines_one_reversible_synthetic_task_and_provider_roles():
    spec = (ROOT / "CENTRAL" / "WORKER_FASE2.md").read_text(encoding="utf-8")
    for required in (
        "TASK-20261212-091",
        "sample_records.json",
        "exatamente três registros inteiramente sintéticos",
        "Groq — executor",
        "Gemini — revisor",
        "GROQ_API_KEY",
        "GEMINI_API_KEY",
        "10 chamadas por dia UTC",
        "12.000 tokens de entrada por dia",
        "2.048 tokens de saída reservados por dia",
        "512 tokens de saída por chamada",
        "somente o evento workflow_dispatch",
        "sem schedule, cron",
        "worker/TASK-20261212-091",
        "pytest no CI",
        "para. Não aprovar",
    ):
        assert required in spec


def test_first_real_phase2_task_is_queued_but_not_started():
    queue = (ROOT / "CENTRAL" / "QUEUE.md").read_text(encoding="utf-8")
    assert "- [ ] [TASK-20261212-091]" in queue
    assert sum(line.startswith("- [ ] [TASK-20261212-091]") for line in queue.splitlines()) == 1


def test_existing_worker_workflow_is_manual_only_and_has_no_provider_secrets():
    workflow = (ROOT / ".github" / "workflows" / "muso-worker.yml").read_text(
        encoding="utf-8"
    )
    trigger_header = workflow.split("\npermissions:", 1)[0].strip()
    assert trigger_header.endswith("on:\n  workflow_dispatch:")
    assert "schedule:" not in trigger_header
    assert "GROQ_API_KEY" not in workflow
    assert "GEMINI_API_KEY" not in workflow
    assert "secrets." not in workflow
    assert "gh pr merge" not in workflow


def test_ci_uses_pytest_and_generated_code_execution_stays_disabled():
    workflow = (ROOT / ".github" / "workflows" / "tests.yml").read_text(
        encoding="utf-8"
    )
    assert "run: python -m pytest -q" in workflow
    artifact = GeneratedCodeArtifact(
        source="print('must remain inert')",
        language="python",
    )
    with pytest.raises(CodeExecutionDisabledError):
        CodeExecutionGate().execute(artifact)


def test_only_approved_provider_endpoints_and_secret_env_names_are_present():
    assert GROQ_API_URL == "https://api.groq.com/openai/v1/chat/completions"
    assert (
        GEMINI_API_URL
        == "https://generativelanguage.googleapis.com/v1beta/interactions"
    )
    groq_source = (ROOT / "src" / "muso" / "providers" / "groq.py").read_text(
        encoding="utf-8"
    )
    gemini_source = (ROOT / "src" / "muso" / "providers" / "gemini.py").read_text(
        encoding="utf-8"
    )
    assert "GROQ_API_KEY" in groq_source
    assert "GEMINI_API_KEY" in gemini_source


def test_missing_preexisting_ledger_fails_before_any_provider_call(tmp_path):
    ledger = tmp_path / "data" / "usage.json"
    calls = []

    with pytest.raises(UsageBudgetError, match="preexistente ausente"):
        _reserve(_budget(ledger), "groq")
        calls.append("groq")

    assert calls == []
    assert not ledger.exists()


def test_corrupt_preexisting_ledger_fails_before_any_provider_call(tmp_path):
    ledger = tmp_path / "usage.json"
    ledger.write_text("{broken", encoding="utf-8")
    calls = []

    with pytest.raises(UsageBudgetError):
        _reserve(_budget(ledger), "groq")
        calls.append("groq")

    assert calls == []
    assert ledger.read_text(encoding="utf-8") == "{broken"


def test_shared_budget_stops_second_provider_at_the_limit(tmp_path):
    ledger = tmp_path / "usage.json"
    _existing_ledger(ledger)
    budget = _budget(ledger, calls_per_day=1)
    provider_calls = []

    _reserve(budget, "groq")
    provider_calls.append("groq")  # local sentinel; no provider object/network
    with pytest.raises(BudgetExceededError):
        _reserve(budget, "gemini")
        provider_calls.append("gemini")

    assert provider_calls == ["groq"]
    assert budget.snapshot()["totals"]["calls"] == 1


def test_non_approved_provider_is_rejected_before_budget_reservation(tmp_path):
    ledger = tmp_path / "usage.json"
    _existing_ledger(ledger)
    budget = _budget(ledger)

    with pytest.raises(UsageBudgetError, match="Provedor não aprovado"):
        _reserve(budget, "other-provider")

    assert budget.snapshot()["totals"]["calls"] == 0
