import json

import pytest

from muso.cli import main
from muso.providers import GenerationResult, GroqProviderError


PLAN = {
    "title": "Revisar documentação local",
    "objective": "Conferir a consistência de uma documentação pública.",
    "steps": ["Ler o documento", "Registrar diferenças"],
    "acceptance_criteria": ["Relatório de diferenças produzido"],
    "risk": "low",
    "requires_approval": False,
}


class FakePlannerProvider:
    name = "gemini"

    def generate(self, request):
        assert "somente um objeto JSON" in request.system_prompt
        assert request.user_prompt == "Planeje uma revisão segura"
        assert request.max_output_tokens == 256
        return GenerationResult(
            provider="gemini",
            model="fake-model",
            text=json.dumps(PLAN, ensure_ascii=False),
            input_tokens=15,
            output_tokens=24,
        )


def test_cli_plan_validates_and_prints_without_enqueuing(monkeypatch, tmp_path, capsys):
    queue_path = tmp_path / "queue.json"
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(queue_path))
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "usage.json"))
    monkeypatch.setattr(
        "muso.cli._provider_from_name",
        lambda _name: FakePlannerProvider(),
    )

    result = main([
        "plan",
        "Planeje",
        "uma",
        "revisão",
        "segura",
        "--provider",
        "gemini",
        "--max-output-tokens",
        "256",
    ])

    output = json.loads(capsys.readouterr().out)
    assert result == 0
    assert output["title"] == PLAN["title"]
    assert not queue_path.exists()


def test_cli_plan_enqueues_only_when_explicitly_requested(
    monkeypatch, tmp_path, capsys
):
    queue_path = tmp_path / "queue.json"
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(queue_path))
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "usage.json"))
    monkeypatch.setattr(
        "muso.cli._provider_from_name",
        lambda _name: FakePlannerProvider(),
    )

    main([
        "plan",
        "Planeje",
        "uma",
        "revisão",
        "segura",
        "--provider",
        "gemini",
        "--max-output-tokens",
        "256",
        "--enqueue",
    ])

    output = json.loads(capsys.readouterr().out)
    from muso.queue import TaskQueue

    tasks = TaskQueue(queue_path).list_tasks()
    assert output["queue_status"] == "pending"
    assert len(tasks) == 1
    assert tasks[0]["status"] == "pending"
    assert "Não executar comandos ou código gerados" in tasks[0]["description"]


def test_cli_plan_fails_closed_when_provider_is_disabled(monkeypatch, capsys):
    def disabled(_name):
        raise GroqProviderError("Integração desativada.")

    monkeypatch.setattr("muso.cli._provider_from_name", disabled)

    with pytest.raises(SystemExit) as exc:
        main(["plan", "Uma tarefa", "--provider", "gemini"])

    assert exc.value.code == 2
    assert "Integração desativada" in capsys.readouterr().err
