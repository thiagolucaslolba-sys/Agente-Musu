from datetime import datetime, timezone
import json
from pathlib import Path

import pytest

from muso.worker_observe import ObservationError, read_budget, read_queue, render_report


def test_queue_selects_at_most_one_pending_without_mutating_source(tmp_path: Path):
    queue = tmp_path / "QUEUE.md"
    original = (
        "- [ ] [TASK-20261212-090] first task\n"
        "- [ ] [TASK-20261212-091] second task\n"
        "- [~] [TASK-20261212-092] active task\n"
        "- [x] [TASK-20261212-093] completed task\n"
    )
    queue.write_text(original, encoding="utf-8")
    result = read_queue(queue)
    assert result["selected"] is None
    assert result["counts"] == {"pending": 2, "in_progress": 1, "done": 1, "blocked": 0}
    assert queue.read_text(encoding="utf-8") == original


def test_queue_selects_oldest_single_pending_when_no_task_is_active(tmp_path: Path):
    queue = tmp_path / "QUEUE.md"
    queue.write_text(
        "- [ ] [TASK-20261212-090] first\n- [ ] [TASK-20261212-091] second\n",
        encoding="utf-8",
    )
    result = read_queue(queue)
    assert result["selected"]["id"] == "TASK-20261212-090"


def test_queue_rejects_duplicate_or_malformed_task_records(tmp_path: Path):
    queue = tmp_path / "QUEUE.md"
    queue.write_text(
        "- [ ] [TASK-20261212-090] first\n- [x] [TASK-20261212-090] duplicate\n",
        encoding="utf-8",
    )
    with pytest.raises(ObservationError):
        read_queue(queue)


def test_missing_budget_fails_closed(tmp_path: Path):
    result = read_budget(tmp_path / "missing.json", today="2026-12-12")
    assert result["valid"] is False
    assert result["status"] == "unavailable"


def test_valid_budget_is_read_only_and_reports_usage(tmp_path: Path):
    ledger = tmp_path / "usage.json"
    raw = {
        "version": 1,
        "days": {
            "2026-12-12": {
                "providers": {
                    "gemini": {
                        "calls": 2,
                        "estimated_input_tokens": 300,
                        "reserved_output_tokens": 200,
                        "reported_input_tokens": 250,
                        "reported_output_tokens": 180,
                        "failed_calls": 0,
                    }
                }
            }
        },
    }
    ledger.write_text(json.dumps(raw), encoding="utf-8")
    before = ledger.read_bytes()
    result = read_budget(ledger, today="2026-12-12")
    assert result["valid"] is True
    assert result["usage"] == {"calls": 2, "input_tokens": 300, "output_tokens": 200}
    assert ledger.read_bytes() == before


def test_malformed_budget_fails_closed(tmp_path: Path):
    ledger = tmp_path / "usage.json"
    ledger.write_text('{"version": 99, "days": {}}', encoding="utf-8")
    assert read_budget(ledger, today="2026-12-12")["valid"] is False


def test_report_states_no_mutation_or_external_calls(tmp_path: Path):
    queue = tmp_path / "QUEUE.md"
    queue.write_text("- [x] [TASK-20261212-090] done\n", encoding="utf-8")
    report = render_report(
        queue,
        tmp_path / "missing.json",
        generated_at=datetime(2026, 12, 12, tzinfo=timezone.utc),
    )
    assert "nenhuma tarefa elegível" in report
    assert "Chamada a provedor externo: nenhuma" in report
    assert "Alteração de estado da fila: nenhuma" in report
    assert "Orçamento" in report


def test_workflow_contract_is_observation_only_and_schedule_gated():
    workflow = (
        Path(__file__).resolve().parents[1]
        / ".github"
        / "workflows"
        / "muso-worker-observe.yml"
    ).read_text(encoding="utf-8")
    assert 'cron: "*/5 * * * *"' in workflow
    assert "workflow_dispatch:" in workflow
    assert "permissions:\n  contents: read" in workflow
    assert "group: ${{ github.repository }}-muso-worker-observation" in workflow
    assert "cancel-in-progress: false" in workflow
    assert "timeout-minutes: 4" in workflow
    assert "if: ${{ cancelled() }}" in workflow
    assert "vars.MUSO_WORKER_SCHEDULE_ENABLED == 'true'" in workflow
    assert "github.event_name == 'workflow_dispatch'" in workflow
    assert "persist-credentials: false" in workflow
    assert "data/usage.json" in workflow
    assert "GITHUB_STEP_SUMMARY" in workflow
    assert "secrets." not in workflow
    assert "pull-requests:" not in workflow
    assert "contents: write" not in workflow
    assert "gh pr" not in workflow
    assert "gh workflow" not in workflow

    # Keep the already-integrated synthetic dry-run workflow independent.
    dry_run = (
        Path(__file__).resolve().parents[1]
        / ".github"
        / "workflows"
        / "muso-worker.yml"
    ).read_text(encoding="utf-8")
    assert "workflow_dispatch:" in dry_run
    assert "schedule:" not in dry_run
    assert "group: muso-worker-dry-run" in dry_run
    assert "Check for an existing open proof PR" in dry_run
    assert "gh pr merge" not in dry_run
