import pytest

from muso.cli import main
from muso.providers import GenerationResult, GroqProviderError


class FakeProvider:
    def __init__(self, name, text, seen):
        self.name = name
        self.text = text
        self.seen = seen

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


def test_collab_calls_two_explicit_providers_and_records_budget(
    monkeypatch, tmp_path, capsys
):
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "usage.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "reports"))
    monkeypatch.setenv("MUSO_MAX_CALLS_PER_DAY", "2")
    seen = []
    providers = {
        "gemini": FakeProvider("gemini", "Análise inicial.", seen),
        "groq": FakeProvider("groq", "Revisão com ressalvas.", seen),
    }
    monkeypatch.setattr("muso.cli._provider_from_name", lambda name: providers[name])

    result = main([
        "collab",
        "Verifique uma melhoria sintética",
        "--primary",
        "gemini",
        "--reviewer",
        "groq",
        "--max-output-tokens",
        "64",
    ])

    output = capsys.readouterr()
    assert result == 0
    assert len(seen) == 2
    assert seen[0][0] == "gemini"
    assert seen[1][0] == "groq"
    assert "Análise inicial." in output.out
    assert "Revisão com ressalvas." in output.out
    assert "Uso registrado" in output.err


def test_collab_rejects_same_provider_without_calling_api(monkeypatch):
    called = []
    monkeypatch.setattr("muso.cli._provider_from_name", lambda name: called.append(name))

    with pytest.raises(SystemExit) as exc:
        main([
            "collab",
            "Tarefa sintética",
            "--primary",
            "gemini",
            "--reviewer",
            "gemini",
        ])

    assert exc.value.code == 2
    assert called == []


def test_collab_stops_before_second_api_when_budget_is_exhausted(
    monkeypatch, tmp_path, capsys
):
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "usage.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "reports"))
    monkeypatch.setenv("MUSO_MAX_CALLS_PER_DAY", "1")
    seen = []
    providers = {
        "gemini": FakeProvider("gemini", "Análise preservada.", seen),
        "groq": FakeProvider("groq", "Não deve ser chamada.", seen),
    }
    monkeypatch.setattr("muso.cli._provider_from_name", lambda name: providers[name])

    result = main([
        "collab",
        "Tarefa sintética",
        "--primary",
        "gemini",
        "--reviewer",
        "groq",
        "--max-output-tokens",
        "64",
    ])

    output = capsys.readouterr()
    assert result == 3
    assert len(seen) == 1
    assert "Análise preservada." in output.out
    assert "REVISÃO NÃO EXECUTADA" in output.err


def test_collab_records_reviewer_failure_and_keeps_primary_result(
    monkeypatch, tmp_path, capsys
):
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "usage.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "reports"))
    seen = []

    class FailingReviewer:
        name = "groq"

        def generate(self, request):
            seen.append(request)
            raise GroqProviderError("Erro simulado do revisor.")

    providers = {
        "gemini": FakeProvider("gemini", "Resultado primário.", seen),
        "groq": FailingReviewer(),
    }
    monkeypatch.setattr("muso.cli._provider_from_name", lambda name: providers[name])

    result = main([
        "collab",
        "Tarefa pública",
        "--primary",
        "gemini",
        "--reviewer",
        "groq",
        "--max-output-tokens",
        "64",
    ])

    output = capsys.readouterr()
    assert result == 3
    assert "Resultado primário." in output.out
    assert "REVISÃO FALHOU" in output.err
