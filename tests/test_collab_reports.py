import json

import pytest

from muso.collab_reports import (
    CollaborationReportError,
    CollaborationReportStore,
    render_collaboration_report,
)


def test_report_round_trip_and_read_only_render(tmp_path):
    store = CollaborationReportStore(tmp_path / "reports")
    record = store.create(
        primary_provider="gemini",
        reviewer_provider="groq",
        primary_estimated_input_tokens=32,
        max_output_tokens=64,
    )
    record["primary"]["status"] = "succeeded"
    record["primary"]["model"] = "fake-model"
    record["primary"]["reported_input_tokens"] = 30
    record["primary"]["reported_output_tokens"] = 12
    record["primary"]["started_at"] = record["created_at"]
    record["primary"]["finished_at"] = record["created_at"]
    record["reviewer"]["status"] = "blocked"
    record["reviewer"]["error_type"] = "BudgetExceededError"
    store.update(record)

    loaded = store.load(record["id"])
    assert loaded["status"] == "in_progress"
    rendered = render_collaboration_report(record["id"], report_dir=store.directory)
    assert "gemini / fake-model" in rendered
    assert "BudgetExceededError (mensagem omitida)" in rendered
    assert "Solicitação original" not in rendered


def test_report_validates_shape_before_render(tmp_path):
    store = CollaborationReportStore(tmp_path / "reports")
    record = store.create(
        primary_provider="gemini",
        reviewer_provider="groq",
        primary_estimated_input_tokens=1,
        max_output_tokens=64,
    )
    record["primary"]["user_prompt"] = "must never be accepted"
    with pytest.raises(CollaborationReportError, match="Estrutura da etapa"):
        store.update(record)


def test_report_limits_saved_output_size(tmp_path):
    store = CollaborationReportStore(tmp_path / "reports")
    record = store.create(
        primary_provider="gemini",
        reviewer_provider="groq",
        primary_estimated_input_tokens=1,
        max_output_tokens=64,
        save_content=True,
    )
    record["primary"]["output"] = "x" * 12_001
    with pytest.raises(CollaborationReportError, match="Saída excede"):
        store.update(record)


def test_report_json_rejects_unknown_top_level_fields(tmp_path):
    store = CollaborationReportStore(tmp_path / "reports")
    record = store.create(
        primary_provider="gemini",
        reviewer_provider="groq",
        primary_estimated_input_tokens=1,
        max_output_tokens=64,
    )
    record["prompt"] = "not allowed"
    with pytest.raises(CollaborationReportError, match="Estrutura do relatório"):
        store.update(record)


def test_report_rejects_corrupt_json_and_invalid_ids(tmp_path):
    store = CollaborationReportStore(tmp_path / "reports")
    with pytest.raises(CollaborationReportError, match="ID inválido"):
        store.load("../outside")
    record = store.create(
        primary_provider="gemini",
        reviewer_provider="groq",
        primary_estimated_input_tokens=1,
        max_output_tokens=64,
    )
    path = store.directory / f"{record['id']}.json"
    path.write_text("{corrupted", encoding="utf-8")
    with pytest.raises(CollaborationReportError, match="Não foi possível ler"):
        store.load(record["id"])


def test_report_rejects_duplicate_json_keys(tmp_path):
    store = CollaborationReportStore(tmp_path / "reports")
    record = store.create(
        primary_provider="gemini",
        reviewer_provider="groq",
        primary_estimated_input_tokens=1,
        max_output_tokens=64,
    )
    path = store.directory / f"{record['id']}.json"
    path.write_text('{"schema_version":1,"schema_version":1}', encoding="utf-8")
    with pytest.raises(CollaborationReportError, match="chave duplicada"):
        store.load(record["id"])


def test_report_id_collision_is_exclusive_and_atomic(tmp_path):
    from concurrent.futures import ThreadPoolExecutor

    report_dir = tmp_path / "reports"

    def create_report():
        store = CollaborationReportStore(
            report_dir, id_factory=lambda: "a" * 32
        )
        try:
            store.create(
                primary_provider="gemini",
                reviewer_provider="groq",
                primary_estimated_input_tokens=10,
                max_output_tokens=64,
            )
            return "created"
        except CollaborationReportError:
            return "collision"

    with ThreadPoolExecutor(max_workers=2) as executor:
        outcomes = list(executor.map(lambda _index: create_report(), range(2)))

    assert sorted(outcomes) == ["collision", "created"]
    final_path = report_dir / f"C-{'a' * 32}.json"
    assert final_path.exists()
    assert json.loads(final_path.read_text(encoding="utf-8"))["id"] == f"C-{'a' * 32}"


def test_report_permissions_are_restricted_when_supported(tmp_path):
    import os
    import stat

    store = CollaborationReportStore(tmp_path / "private-reports")
    record = store.create(
        primary_provider="gemini",
        reviewer_provider="groq",
        primary_estimated_input_tokens=10,
        max_output_tokens=64,
    )
    if os.name != "nt":
        directory_mode = stat.S_IMODE(store.directory.stat().st_mode)
        file_mode = stat.S_IMODE(
            (store.directory / f"{record['id']}.json").stat().st_mode
        )
        assert directory_mode & 0o077 == 0
        assert file_mode & 0o077 == 0
