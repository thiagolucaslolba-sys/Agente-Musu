import json

import pytest

from muso.cli import main
from muso.collaboration_report import CollaborationReportError, save_collaboration_report
from muso.providers import GenerationResult, GroqProviderError


class FakeProvider:
    def __init__(self, name, text, seen):
        self.name = name
        self.text = text
        self.seen = seen

    def generate(self, request):
        self.seen.append((self.name, request))
        return GenerationResult(
            provider=self.name,
            model=f"{self.name}-fake-model",
            text=self.text,
            input_tokens=13,
            output_tokens=7,
        )


def _configure(monkeypatch, tmp_path, *, max_calls=2):
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "usage.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "reports"))
    monkeypatch.setenv("MUSO_MAX_CALLS_PER_DAY", str(max_calls))


def _report(tmp_path):
    files = list((tmp_path / "reports").glob("*.json"))
    assert len(files) == 1
    return files[0], json.loads(files[0].read_text(encoding="utf-8"))


def test_collab_persists_metadata_without_prompt_or_outputs(monkeypatch, tmp_path, capsys):
    _configure(monkeypatch, tmp_path)
    seen = []
    providers = {
        "gemini": FakeProvider("gemini", "Análise privada de saída.", seen),
        "groq": FakeProvider("groq", "Revisão privada de saída.", seen),
    }
    monkeypatch.setattr("muso.cli._provider_from_name", lambda name: providers[name])
    secret_prompt = "PROMPT_PRIVADO_NAO_PERSISTIR_91af"

    result = main([
        "collab",
        secret_prompt,
        "--primary", "gemini",
        "--reviewer", "groq",
        "--max-output-tokens", "64",
        "--task-id", "TASK-20261210-006",
    ])

    captured = capsys.readouterr()
    path, report = _report(tmp_path)
    raw = path.read_text(encoding="utf-8")
    assert result == 0
    assert len(seen) == 2
    assert "Relatório salvo:" in captured.err
    assert secret_prompt not in raw
    assert "Análise privada de saída." not in raw
    assert "Revisão privada de saída." not in raw
    assert report["status"] == "completed"
    assert report["task_id"] == "TASK-20261210-006"
    assert report["primary"]["reported_input_tokens"] == 13
    assert report["reviewer"]["reported_output_tokens"] == 7
    assert report["primary_output"] is None
    assert report["reviewer_output"] is None
    assert report["content_saved"] is False


def test_collab_saves_outputs_only_with_explicit_opt_in(monkeypatch, tmp_path, capsys):
    _configure(monkeypatch, tmp_path)
    seen = []
    providers = {
        "gemini": FakeProvider("gemini", "Saída primária.", seen),
        "groq": FakeProvider("groq", "Saída do revisor.", seen),
    }
    monkeypatch.setattr("muso.cli._provider_from_name", lambda name: providers[name])
    secret_prompt = "PROMPT_PRIVADO_NAO_PERSISTIR_27bc"

    result = main([
        "collab",
        secret_prompt,
        "--primary", "gemini",
        "--reviewer", "groq",
        "--save-content",
    ])

    capsys.readouterr()
    path, report = _report(tmp_path)
    raw = path.read_text(encoding="utf-8")
    assert result == 0
    assert secret_prompt not in raw
    assert report["content_saved"] is True
    assert report["primary_output"] == "Saída primária."
    assert report["reviewer_output"] == "Saída do revisor."


def test_collab_persists_primary_when_reviewer_is_blocked(monkeypatch, tmp_path, capsys):
    _configure(monkeypatch, tmp_path, max_calls=1)
    seen = []
    providers = {
        "gemini": FakeProvider("gemini", "Análise preservada na tela.", seen),
        "groq": FakeProvider("groq", "Não deve ser chamado.", seen),
    }
    monkeypatch.setattr("muso.cli._provider_from_name", lambda name: providers[name])

    result = main([
        "collab",
        "Tarefa sintética",
        "--primary", "gemini",
        "--reviewer", "groq",
        "--max-output-tokens", "64",
    ])

    captured = capsys.readouterr()
    _, report = _report(tmp_path)
    assert result == 3
    assert len(seen) == 1
    assert "Análise preservada na tela." in captured.out
    assert report["status"] == "reviewer_blocked"
    assert report["primary"]["status"] == "completed"
    assert report["reviewer"]["status"] == "blocked"
    assert report["failure_stage"] == "reviewer"
    assert report["failure_type"] == "BudgetExceededError"
    assert report["primary_output"] is None


def test_collab_persists_failure_class_without_error_text(monkeypatch, tmp_path, capsys):
    _configure(monkeypatch, tmp_path)

    class FailingProvider:
        name = "gemini"

        def generate(self, request):
            raise GroqProviderError("SEGREDO_DE_ERRO_NAO_PERSISTIR")

    monkeypatch.setattr(
        "muso.cli._provider_from_name",
        lambda name: FailingProvider() if name == "gemini" else FakeProvider(name, "unused", []),
    )

    with pytest.raises(SystemExit) as exc:
        main([
            "collab",
            "Solicitação sintética",
            "--primary", "gemini",
            "--reviewer", "groq",
            "--max-output-tokens", "64",
        ])

    _, report = _report(tmp_path)
    raw = json.dumps(report, ensure_ascii=False)
    assert exc.value.code == 2
    assert report["status"] == "primary_failed"
    assert report["primary"]["status"] == "failed"
    assert report["failure_type"] == "GroqProviderError"
    assert "SEGREDO_DE_ERRO_NAO_PERSISTIR" not in raw
    assert "Solicitação sintética" not in raw


def test_collab_checkpoints_primary_before_reviewer_process_interruption(
    monkeypatch, tmp_path
):
    _configure(monkeypatch, tmp_path)
    seen = []
    primary = FakeProvider("gemini", "Saída não persistida.", seen)

    class SimulatedProcessInterruption(BaseException):
        pass

    class InterruptingReviewer:
        name = "groq"

        def generate(self, request):
            raise SimulatedProcessInterruption()

    providers = {"gemini": primary, "groq": InterruptingReviewer()}
    monkeypatch.setattr("muso.cli._provider_from_name", lambda name: providers[name])
    private_prompt = "PROMPT_NAO_DEVE_IR_PARA_O_DISCO_8c21"

    with pytest.raises(SimulatedProcessInterruption):
        main([
            "collab",
            private_prompt,
            "--primary", "gemini",
            "--reviewer", "groq",
            "--max-output-tokens", "64",
        ])

    path, report = _report(tmp_path)
    raw = path.read_text(encoding="utf-8")
    assert report["status"] == "in_progress"
    assert report["finished_at"] is None
    assert report["primary"]["status"] == "completed"
    assert report["reviewer"]["status"] == "pending"
    assert report["primary_output"] is None
    assert private_prompt not in raw
    assert "Saída não persistida." not in raw


def test_collab_fails_closed_when_initial_report_cannot_be_saved(
    monkeypatch, tmp_path, capsys
):
    _configure(monkeypatch, tmp_path)
    provider_calls = []

    class FakeProvider:
        name = "gemini"

        def generate(self, request):
            provider_calls.append(request)
            raise AssertionError("provider must not be called")

    monkeypatch.setattr(
        "muso.cli.save_collaboration_report",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            CollaborationReportError("Falha simulada de armazenamento.")
        ),
    )
    monkeypatch.setattr(
        "muso.cli._provider_from_name",
        lambda _name: FakeProvider(),
    )

    with pytest.raises(SystemExit) as exc:
        main([
            "collab", "Tarefa sintética",
            "--primary", "gemini", "--reviewer", "groq",
            "--max-output-tokens", "64",
        ])

    output = capsys.readouterr()
    assert exc.value.code == 2
    assert provider_calls == []
    assert "nenhum provedor foi chamado" in output.err.lower()
    assert "AVISO: relatório" in output.err


def test_collab_does_not_call_primary_without_reserved_checkpoint(
    monkeypatch, tmp_path, capsys
):
    _configure(monkeypatch, tmp_path)
    provider_calls = []
    save_calls = 0

    class FakeProvider:
        name = "gemini"

        def generate(self, request):
            provider_calls.append(request)
            return GenerationResult(
                provider=self.name,
                model="fake-model",
                text="não deve acontecer",
                input_tokens=1,
                output_tokens=1,
            )

    def fail_second_checkpoint(*args, **kwargs):
        nonlocal save_calls
        save_calls += 1
        if save_calls == 2:
            raise CollaborationReportError("Falha simulada no checkpoint de reserva.")
        return save_collaboration_report(*args, **kwargs)

    monkeypatch.setattr("muso.cli.save_collaboration_report", fail_second_checkpoint)
    monkeypatch.setattr("muso.cli._provider_from_name", lambda _name: FakeProvider())

    with pytest.raises(SystemExit) as exc:
        main([
            "collab", "Tarefa sintética",
            "--primary", "gemini", "--reviewer", "groq",
            "--max-output-tokens", "64",
        ])

    output = capsys.readouterr()
    _, report = _report(tmp_path)
    assert exc.value.code == 2
    assert provider_calls == []
    assert report["status"] == "in_progress"
    assert report["primary"]["status"] == "not_started"
    assert "A reserva local foi mantida" in output.err
    assert "nenhum provedor foi chamado" in output.err.lower()
