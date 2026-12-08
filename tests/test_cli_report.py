import builtins
import json

from muso.cli import main


def _task():
    return {
        "id": "abc123def0",
        "title": "Relatório local sintético",
        "description": "Não deve ser reproduzida.",
        "acceptance_criteria": "Não deve ser reproduzido.",
        "status": "in_progress",
        "created_at": "2026-12-08T00:00:00+00:00",
        "updated_at": "2026-12-08T00:05:00+00:00",
        "block_reason": "",
    }


def test_report_cli_is_read_only_and_does_not_import_providers(
    monkeypatch, tmp_path, capsys
):
    queue_file = tmp_path / "queue.json"
    queue_file.write_text(json.dumps([_task()]), encoding="utf-8")
    before = queue_file.read_bytes()
    usage_file = tmp_path / "usage.json"
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(queue_file))
    monkeypatch.setenv("MUSO_USAGE_FILE", str(usage_file))

    original_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name.startswith("muso.providers"):
            raise AssertionError("report não deve importar adaptadores de provedores")
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)

    result = main(["report", "--task", "abc123def0"])

    output = capsys.readouterr().out
    assert result == 0
    assert "Relatório local sintético" in output
    assert "Status: em andamento" in output
    assert "Não deve ser reproduzida" not in output
    assert queue_file.read_bytes() == before
    assert not usage_file.exists()


def test_report_cli_returns_two_for_unknown_id(monkeypatch, tmp_path, capsys):
    queue_file = tmp_path / "queue.json"
    queue_file.write_text(json.dumps([_task()]), encoding="utf-8")
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(queue_file))

    result = main(["report", "--task", "ffffffffff"])

    captured = capsys.readouterr()
    assert result == 2
    assert "Erro no relatório: Sem registro" in captured.err
    assert "abc123def0" in captured.err
