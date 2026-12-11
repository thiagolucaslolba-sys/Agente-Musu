import json
from pathlib import Path

import pytest

from muso.cli import main
from muso.collab_reports import CollaborationReportStore
from muso.providers import GenerationResult, GroqProviderError


class FakeProvider:
    def __init__(self, name, text, seen):
        self.name = name
        self.text = text
        self.seen = seen
        self.model = "fake-model"

    def generate(self, request):
        self.seen.append((self.name, request))
        if self.name == "groq":
            assert "Análise do primeiro provedor" in request.user_prompt
        return GenerationResult(
            provider=self.name,
            model="fake-model",
            text=self.text,
            input_tokens=10,
            output_tokens=6,
        )


def _report_files(directory):
    return sorted(Path(directory).glob("C-*.json"))


def test_collab_calls_two_explicit_providers_and_persists_private_metadata_only(
    monkeypatch, tmp_path, capsys
):
    report_dir = tmp_path / "collab reports"
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "usage.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(report_dir))
    monkeypatch.setenv("MUSO_MAX_CALLS_PER_DAY", "2")
    seen = []
    providers = {
        "gemini": FakeProvider("gemini", "Análise inicial.", seen),
        "groq": FakeProvider("groq", "Revisão com ressalvas.", seen),
    }
    monkeypatch.setattr("muso.cli._provider_from_name", lambda name: providers[name])

    result = main([
        "collab",
        "GROQ_API_KEY=synthetic-secret prompt should not persist",
        "--primary", "gemini",
        "--reviewer", "groq",
        "--max-output-tokens", "64",
    ])

    output = capsys.readouterr()
    assert result == 0
    assert len(seen) == 2
    assert seen[0][0] == "gemini"
    assert seen[1][0] == "groq"
    assert "Análise inicial." in output.out
    assert "Revisão com ressalvas." in output.out
    assert "Uso registrado" in output.err
    assert "muso collab-report --id C-" in output.err

    files = _report_files(report_dir)
    assert len(files) == 1
    raw = files[0].read_text(encoding="utf-8")
    data = json.loads(raw)
    assert data["status"] == "completed"
    assert data["content_saved"] is False
    assert data["primary"]["provider"] == "gemini"
    assert data["primary"]["model"] == "fake-model"
    assert data["primary"]["reported_input_tokens"] == 10
    assert data["reviewer"]["reported_output_tokens"] == 6
    assert "synthetic-secret" not in raw
    assert "GROQ_API_KEY" not in raw
    assert "Análise inicial." not in raw
    assert "Revisão com ressalvas." not in raw
    assert "user_prompt" not in raw
    assert "system_prompt" not in raw
    assert "error_message" not in raw

    report_id = data["id"]
    monkeypatch.setattr(
        "muso.cli._provider_from_name",
        lambda _name: pytest.fail("collab-report não pode inicializar provedor"),
    )
    read_result = main(["collab-report", "--id", report_id])
    rendered = capsys.readouterr()
    assert read_result == 0
    assert "RELATÓRIO DE COLABORAÇÃO" in rendered.out
    assert "Privacidade: prompts nunca são persistidos" in rendered.out


def test_collab_save_content_is_explicit_and_never_saves_prompt(
    monkeypatch, tmp_path, capsys
):
    report_dir = tmp_path / "reports"
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "usage.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(report_dir))
    seen = []
    providers = {
        "gemini": FakeProvider("gemini", "Saída primária guardada.", seen),
        "groq": FakeProvider("groq", "Saída de revisão guardada.", seen),
    }
    monkeypatch.setattr("muso.cli._provider_from_name", lambda name: providers[name])

    result = main([
        "collab", "prompt-privado-sintético",
        "--primary", "gemini", "--reviewer", "groq",
        "--max-output-tokens", "64", "--save-content",
    ])
    output = capsys.readouterr()
    assert result == 0
    assert "--save-content grava as saídas localmente" in output.err

    file = _report_files(report_dir)[0]
    raw = file.read_text(encoding="utf-8")
    record = json.loads(raw)
    assert record["content_saved"] is True
    assert record["primary"]["output"] == "Saída primária guardada."
    assert record["reviewer"]["output"] == "Saída de revisão guardada."
    assert "prompt-privado-sintético" not in raw
    assert "system_prompt" not in raw


def test_collab_rejects_same_provider_without_creating_report(monkeypatch, tmp_path):
    called = []
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "reports"))
    monkeypatch.setattr("muso.cli._provider_from_name", lambda name: called.append(name))

    with pytest.raises(SystemExit) as exc:
        main([
            "collab", "Tarefa sintética",
            "--primary", "gemini", "--reviewer", "gemini",
        ])

    assert exc.value.code == 2
    assert called == []
    assert not _report_files(tmp_path / "reports")


def test_collab_budget_blocks_reviewer_and_persists_primary_result(
    monkeypatch, tmp_path, capsys
):
    report_dir = tmp_path / "reports"
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "usage.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(report_dir))
    monkeypatch.setenv("MUSO_MAX_CALLS_PER_DAY", "1")
    seen = []
    providers = {
        "gemini": FakeProvider("gemini", "Análise preservada.", seen),
        "groq": FakeProvider("groq", "Não deve ser chamada.", seen),
    }
    monkeypatch.setattr("muso.cli._provider_from_name", lambda name: providers[name])

    result = main([
        "collab", "Tarefa sintética",
        "--primary", "gemini", "--reviewer", "groq",
        "--max-output-tokens", "64",
    ])

    output = capsys.readouterr()
    assert result == 3
    assert len(seen) == 1
    assert "Análise preservada." in output.out
    assert "REVISÃO NÃO EXECUTADA" in output.err
    record = json.loads(_report_files(report_dir)[0].read_text(encoding="utf-8"))
    assert record["status"] == "partial"
    assert record["primary"]["status"] == "succeeded"
    assert record["reviewer"]["status"] == "blocked"
    assert record["reviewer"]["error_type"] == "BudgetExceededError"
    assert "Análise preservada." not in json.dumps(record)


def test_collab_records_reviewer_failure_without_error_message(
    monkeypatch, tmp_path, capsys
):
    report_dir = tmp_path / "reports"
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "usage.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(report_dir))
    seen = []

    class FailingReviewer:
        name = "groq"
        model = "fake-review-model"

        def generate(self, request):
            seen.append(request)
            raise GroqProviderError("Erro simulado com conteúdo potencialmente privado.")

    providers = {
        "gemini": FakeProvider("gemini", "Resultado primário.", seen),
        "groq": FailingReviewer(),
    }
    monkeypatch.setattr("muso.cli._provider_from_name", lambda name: providers[name])

    result = main([
        "collab", "Tarefa pública",
        "--primary", "gemini", "--reviewer", "groq",
        "--max-output-tokens", "64",
    ])

    output = capsys.readouterr()
    assert result == 3
    assert "Resultado primário." in output.out
    assert "REVISÃO FALHOU" in output.err
    raw = _report_files(report_dir)[0].read_text(encoding="utf-8")
    record = json.loads(raw)
    assert record["status"] == "partial"
    assert record["primary"]["status"] == "succeeded"
    assert record["reviewer"]["status"] == "failed"
    assert record["reviewer"]["error_type"] == "GroqProviderError"
    assert "Erro simulado com conteúdo potencialmente privado" not in raw
    assert "Tarefa pública" not in raw


def test_collab_primary_failure_is_recorded_without_prompt_or_exception_text(
    monkeypatch, tmp_path, capsys
):
    report_dir = tmp_path / "reports"
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "usage.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(report_dir))

    class FailingPrimary:
        name = "groq"
        model = "fake-model"

        def generate(self, request):
            raise GroqProviderError("Não persistir esta mensagem privada.")

    monkeypatch.setattr(
        "muso.cli._provider_from_name",
        lambda name: FailingPrimary() if name == "groq" else FakeProvider("gemini", "unused", []),
    )

    with pytest.raises(SystemExit) as exc:
        main([
            "collab", "PROMPT-PRIVADO-NAO-SALVAR",
            "--primary", "groq", "--reviewer", "gemini",
            "--max-output-tokens", "64",
        ])

    assert exc.value.code == 2
    raw = _report_files(report_dir)[0].read_text(encoding="utf-8")
    record = json.loads(raw)
    assert record["status"] == "failed"
    assert record["primary"]["status"] == "failed"
    assert record["primary"]["error_type"] == "GroqProviderError"
    assert "PROMPT-PRIVADO-NAO-SALVAR" not in raw
    assert "Não persistir esta mensagem privada" not in raw
