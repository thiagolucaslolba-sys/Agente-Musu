import json

from muso.cli import main
from muso.providers import GenerationResult


PLAN = {
    "title": "Validar fluxo ponta a ponta sintético",
    "objective": "Confirmar a integração local entre planejamento, fila e colaboração.",
    "steps": ["Gerar uma proposta", "Registrar metadados da colaboração"],
    "acceptance_criteria": ["Central reflete fila e relatório sem conteúdo"],
    "risk": "low",
    "requires_approval": False,
}


class FakeProvider:
    def __init__(self, name, calls):
        self.name = name
        self.calls = calls

    def generate(self, request):
        self.calls.append((self.name, request))
        if "somente um objeto JSON" in request.system_prompt:
            text = json.dumps(PLAN, ensure_ascii=False)
        elif self.name == "gemini":
            text = "PRIMARY_OUTPUT_SENTINEL_NAO_PERSISTIR"
        else:
            assert "Análise do primeiro provedor" in request.user_prompt
            text = "REVIEW_OUTPUT_SENTINEL_NAO_PERSISTIR"
        return GenerationResult(
            provider=self.name,
            model=f"{self.name}-offline-fake",
            text=text,
            input_tokens=17,
            output_tokens=11,
        )


def test_offline_e2e_plan_enqueue_central_and_persisted_collaboration(
    monkeypatch, tmp_path, capsys
):
    """Exercise the real CLI orchestration with fakes only; no network or credentials."""
    central_dir = tmp_path / "CENTRAL"
    central_dir.mkdir()
    (central_dir / "QUEUE.md").write_text(
        "# Fila oficial\n- [ ] TASK-OFFICIAL — Manter fila oficial separada\n",
        encoding="utf-8",
    )
    (central_dir / "MEMORY.md").write_text(
        "# Memória\n## M-20261211-001 — Fixture sintética\n- Status: em teste\n",
        encoding="utf-8",
    )

    queue_path = tmp_path / "data" / "queue.json"
    usage_path = tmp_path / "data" / "usage.json"
    reports_dir = tmp_path / "data" / "collaboration_reports"
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(queue_path))
    monkeypatch.setenv("MUSO_USAGE_FILE", str(usage_path))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(reports_dir))
    monkeypatch.setenv("MUSO_MAX_CALLS_PER_DAY", "10")

    calls = []
    providers = {
        "gemini": FakeProvider("gemini", calls),
        "groq": FakeProvider("groq", calls),
    }
    monkeypatch.setattr(
        "muso.cli._provider_from_name",
        lambda name: providers[name],
    )

    # Plan -> enqueue. The fake provider returns only a strict, synthetic plan.
    assert main([
        "plan",
        "Solicitação sintética que não deve ser persistida",
        "--provider", "gemini",
        "--max-output-tokens", "64",
        "--enqueue",
    ]) == 0
    planned_output = json.loads(capsys.readouterr().out)
    assert planned_output["queue_status"] == "pending"
    assert queue_path.exists()

    # Central JSON must expose the CLI queue separately from the official Markdown queue.
    assert main(["central", "--root", str(tmp_path), "--json"]) == 0
    after_plan = json.loads(capsys.readouterr().out)
    assert after_plan["queue"]["counts"]["pending"] == 1
    assert after_plan["local_queue"]["counts"] == {
        "pending": 1,
        "in_progress": 0,
        "completed": 0,
        "blocked": 0,
    }
    assert after_plan["local_queue"]["next"]["title"] == PLAN["title"]
    assert after_plan["budget"]["has_records"] is True
    assert after_plan["budget"]["totals"]["calls"] == 1
    assert after_plan["last_collaboration"] is None

    # Primary + independent reviewer use two distinct fake providers.
    assert main([
        "collab",
        "Solicitação de colaboração sintética sem conteúdo persistente",
        "--primary", "gemini",
        "--reviewer", "groq",
        "--max-output-tokens", "64",
    ]) == 0
    capsys.readouterr()

    report_files = list(reports_dir.glob("*.json"))
    assert len(report_files) == 1
    raw_report = report_files[0].read_text(encoding="utf-8")
    report = json.loads(raw_report)
    assert report["status"] == "completed"
    assert report["content_saved"] is False
    assert report["primary_output"] is None
    assert report["reviewer_output"] is None
    assert "Solicitação de colaboração sintética" not in raw_report
    assert "PRIMARY_OUTPUT_SENTINEL_NAO_PERSISTIR" not in raw_report
    assert "REVIEW_OUTPUT_SENTINEL_NAO_PERSISTIR" not in raw_report

    # Final central snapshot reflects the same pending task, all three fake calls,
    # and safe report metadata only.
    assert main(["central", "--root", str(tmp_path), "--json"]) == 0
    final = capsys.readouterr().out
    payload = json.loads(final)
    assert payload["local_queue"]["counts"]["pending"] == 1
    assert payload["budget"]["totals"]["calls"] == 3
    assert payload["last_collaboration"]["id"] == report["id"]
    assert payload["last_collaboration"]["providers"] == {
        "primary": "gemini",
        "reviewer": "groq",
    }
    assert payload["last_collaboration"]["steps"]["primary"]["reported_output_tokens"] == 11
    assert payload["last_collaboration"]["steps"]["reviewer"]["reported_output_tokens"] == 11
    assert "Solicitação de colaboração sintética" not in final
    assert "PRIMARY_OUTPUT_SENTINEL_NAO_PERSISTIR" not in final
    assert "REVIEW_OUTPUT_SENTINEL_NAO_PERSISTIR" not in final
    assert "prompt" not in final.lower()
    assert [name for name, _ in calls] == ["gemini", "gemini", "groq"]
