from pathlib import Path

import pytest

from muso.worker_dry_run import build_artifacts


def test_builds_exactly_four_auditable_artifacts(tmp_path: Path):
    output = build_artifacts(
        task_id="dry-run-12345-1",
        run_id="12345",
        base_sha="a" * 40,
        output_dir=tmp_path / "worker-runs" / "dry-run-12345-1",
    )
    assert sorted(path.name for path in output.iterdir()) == [
        "DIFF.md",
        "PLAN.md",
        "REPORT.md",
        "TESTS.md",
    ]
    report = (output / "REPORT.md").read_text(encoding="utf-8")
    assert "no real queue task claimed" in report
    assert "Provider activity: none" in report


@pytest.mark.parametrize(
    ("task_id", "run_id", "base_sha"),
    [
        ("../../main", "12345", "a" * 40),
        ("dry-run-abc-1", "abc", "a" * 40),
        ("dry-run-12345-1", "12345", "not-a-sha"),
    ],
)
def test_rejects_invalid_identifiers_and_paths(tmp_path, task_id, run_id, base_sha):
    with pytest.raises(ValueError):
        build_artifacts(
            task_id=task_id,
            run_id=run_id,
            base_sha=base_sha,
            output_dir=tmp_path / "output",
        )


def test_refuses_to_overwrite_existing_task_directory(tmp_path: Path):
    output = tmp_path / "existing"
    output.mkdir()
    with pytest.raises(FileExistsError):
        build_artifacts(
            task_id="dry-run-12345-1",
            run_id="12345",
            base_sha="a" * 40,
            output_dir=output,
        )


def test_worker_workflow_is_scheduled_manual_and_fail_closed():
    workflow = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "muso-worker.yml"
    source = workflow.read_text(encoding="utf-8")
    assert 'cron: "*/5 * * * *"' in source
    assert "workflow_dispatch:" in source
    assert 'BRANCH="worker/$TASK_ID"' in source
    assert "gh workflow run tests.yml --ref" in source
    assert "gh pr create" in source
    assert "gh pr merge" not in source
    assert "--auto" not in source
    assert "GEMINI_API_KEY" not in source
    assert "GROQ_API_KEY" not in source
