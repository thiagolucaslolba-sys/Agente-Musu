import builtins
import json
import os
import stat

import pytest

from muso.cli import main
from muso.collaboration_report import (
    CollaborationReportError,
    load_collaboration_report,
    new_collaboration_report,
    render_collaboration_report,
    save_collaboration_report,
    utc_timestamp,
)


def _completed_report(*, save_content=False):
    report = new_collaboration_report(
        "gemini",
        "groq",
        64,
        task_id="TASK-20261210-006",
        save_content=save_content,
    )
    report["finished_at"] = utc_timestamp()
    report["status"] = "completed"
    report["primary"].update(
        {
            "model": "gemini-test",
            "estimated_input_tokens": 20,
            "reported_input_tokens": 18,
            "reserved_output_tokens": 64,
            "reported_output_tokens": 12,
            "status": "completed",
        }
    )
    report["reviewer"].update(
        {
            "model": "groq-test",
            "estimated_input_tokens": 38,
            "reported_input_tokens": 34,
            "reserved_output_tokens": 64,
            "reported_output_tokens": 9,
            "status": "completed",
        }
    )
    if save_content:
        report["primary_output"] = "Análise sintética."
        report["reviewer_output"] = "Revisão sintética."
    return report


def test_report_roundtrip_contains_only_validated_metadata_by_default(tmp_path):
    report = _completed_report()
    path = save_collaboration_report(report, directory=tmp_path)

    stored_text = path.read_text(encoding="utf-8")
    loaded = load_collaboration_report(report["id"], directory=tmp_path)

    assert loaded == report
    assert "prompt" not in stored_text.lower()
    assert "Análise sintética." not in stored_text
    assert "Revisão sintética." not in stored_text
    assert loaded["task_id"] == "TASK-20261210-006"
    assert loaded["primary"]["reported_input_tokens"] == 18
    assert loaded["reviewer"]["reported_output_tokens"] == 9
    if os.name == "posix":
        assert stat.S_IMODE(path.stat().st_mode) & 0o077 == 0
        assert stat.S_IMODE(tmp_path.stat().st_mode) & 0o077 == 0


def test_report_content_is_only_stored_after_explicit_opt_in(tmp_path):
    report = _completed_report(save_content=True)
    save_collaboration_report(report, directory=tmp_path)

    loaded = load_collaboration_report(report["id"], directory=tmp_path)
    assert loaded["content_saved"] is True
    assert loaded["primary_output"] == "Análise sintética."
    assert loaded["reviewer_output"] == "Revisão sintética."


def test_report_rejects_invalid_id_corrupt_json_and_unknown_fields(tmp_path):
    with pytest.raises(CollaborationReportError, match="ID inválido"):
        load_collaboration_report("../outside", directory=tmp_path)

    report = _completed_report()
    path = save_collaboration_report(report, directory=tmp_path)
    path.write_text("{broken", encoding="utf-8")
    with pytest.raises(CollaborationReportError, match="JSON inválido"):
        load_collaboration_report(report["id"], directory=tmp_path)

    report["unexpected"] = "should fail closed"
    with pytest.raises(CollaborationReportError, match="Estrutura"):
        save_collaboration_report(report, directory=tmp_path / "other")


def test_report_cli_is_read_only_and_does_not_import_providers(
    monkeypatch, tmp_path, capsys
):
    report = _completed_report()
    save_collaboration_report(report, directory=tmp_path)
    usage_file = tmp_path / "usage.json"
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path))
    monkeypatch.setenv("MUSO_USAGE_FILE", str(usage_file))

    original_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name.startswith("muso.providers"):
            raise AssertionError("collab-report não deve importar provedores")
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)
    result = main(["collab-report", "--id", report["id"]])

    output = capsys.readouterr().out
    assert result == 0
    assert "RELATÓRIO DE COLABORAÇÃO" in output
    assert "Análise primária: gemini — completed" in output
    assert "Revisão: groq — completed" in output
    assert not usage_file.exists()


def test_report_cli_rejects_corrupted_report_without_partial_output(
    monkeypatch, tmp_path, capsys
):
    report = _completed_report()
    path = save_collaboration_report(report, directory=tmp_path)
    path.write_text('{"status":"completed"}', encoding="utf-8")
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path))

    result = main(["collab-report", "--id", report["id"]])

    captured = capsys.readouterr()
    assert result == 2
    assert captured.out == ""
    assert "Estrutura do relatório inválida" in captured.err


def test_report_creation_is_no_clobber_and_checkpoint_update_is_atomic(tmp_path):
    report = _completed_report()
    path = save_collaboration_report(report, directory=tmp_path)
    original = path.read_text(encoding="utf-8")

    with pytest.raises(CollaborationReportError, match="Já existe"):
        save_collaboration_report(report, directory=tmp_path)

    report["status"] = "reviewer_failed"
    report["failure_stage"] = "reviewer"
    report["failure_type"] = "ProviderError"
    report["reviewer"]["status"] = "failed"
    report["finished_at"] = utc_timestamp()
    updated = save_collaboration_report(
        report,
        directory=tmp_path,
        replace_existing=True,
    )

    assert updated == path
    assert path.read_text(encoding="utf-8") != original
    assert load_collaboration_report(report["id"], directory=tmp_path)["status"] == "reviewer_failed"


def test_report_checkpoint_update_refuses_symlink_destination(tmp_path):
    report = _completed_report()
    path = save_collaboration_report(report, directory=tmp_path)
    target = tmp_path / "target.json"
    target.write_text("do not overwrite", encoding="utf-8")
    path.unlink()
    try:
        path.symlink_to(target)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks are unavailable on this platform")

    report["status"] = "reviewer_failed"
    report["failure_stage"] = "reviewer"
    report["failure_type"] = "ProviderError"
    report["reviewer"]["status"] = "failed"
    with pytest.raises(CollaborationReportError, match="arquivo regular"):
        save_collaboration_report(
            report,
            directory=tmp_path,
            replace_existing=True,
        )
    assert target.read_text(encoding="utf-8") == "do not overwrite"


def test_report_rejects_contradictory_terminal_and_in_progress_states(tmp_path):
    completed = _completed_report()
    completed["reviewer"]["status"] = "pending"
    with pytest.raises(CollaborationReportError, match="contradiz"):
        save_collaboration_report(completed, directory=tmp_path)

    in_progress = new_collaboration_report("gemini", "groq", 64)
    in_progress["finished_at"] = utc_timestamp()
    with pytest.raises(CollaborationReportError, match="em andamento"):
        save_collaboration_report(in_progress, directory=tmp_path / "in-progress")

    failed = _completed_report()
    failed["status"] = "reviewer_failed"
    failed["failure_stage"] = "reviewer"
    failed["failure_type"] = "ProviderError"
    failed["reviewer"]["status"] = "failed"
    failed["primary"]["status"] = "failed"
    with pytest.raises(CollaborationReportError, match="contradiz"):
        save_collaboration_report(failed, directory=tmp_path / "failed")


def test_maximum_unicode_and_escaped_outputs_roundtrip_under_file_limit(tmp_path):
    report = _completed_report(save_content=True)
    report["primary_output"] = "\x00" * 32_000
    report["reviewer_output"] = "😀" * 32_000
    path = save_collaboration_report(report, directory=tmp_path)

    loaded = load_collaboration_report(report["id"], directory=tmp_path)
    assert loaded["primary_output"] == report["primary_output"]
    assert loaded["reviewer_output"] == report["reviewer_output"]
    assert path.stat().st_size <= 512_000


def test_reader_rejects_oversized_non_report_file_before_parsing(tmp_path):
    report = _completed_report()
    path = save_collaboration_report(report, directory=tmp_path)
    path.write_bytes(b"x" * 512_001)

    with pytest.raises(CollaborationReportError, match="tamanho máximo"):
        load_collaboration_report(report["id"], directory=tmp_path)


def test_report_rejects_duplicate_json_keys_on_read(tmp_path):
    report = _completed_report()
    path = save_collaboration_report(report, directory=tmp_path)
    path.write_text('{"schema_version":1,"schema_version":1}', encoding="utf-8")

    with pytest.raises(CollaborationReportError, match="chave duplicada"):
        load_collaboration_report(report["id"], directory=tmp_path)


def test_report_checks_encoded_size_before_creating_file(monkeypatch, tmp_path):
    report = _completed_report()
    monkeypatch.setattr("muso.collaboration_report.MAX_REPORT_BYTES", 100)

    with pytest.raises(CollaborationReportError, match="tamanho máximo"):
        save_collaboration_report(report, directory=tmp_path)

    assert not list(tmp_path.glob("*.json"))
