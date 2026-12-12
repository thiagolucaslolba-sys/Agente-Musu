from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
DESIGN = ROOT / "CENTRAL" / "WORKER_DESIGN.md"
QUEUE_IMPL = ROOT / "src" / "muso" / "queue.py"
BUDGET_IMPL = ROOT / "src" / "muso" / "budget.py"


def test_worker_design_documents_all_phases_and_safe_boundary():
    design = DESIGN.read_text(encoding="utf-8")
    for heading in (
        "## 1. Objetivo",
        "### Fase 0",
        "### Fase 1",
        "### Fase 2",
        "## 4. Contrato do worker",
        "## 5. Orçamento e custo",
        "## 6. Segurança e autoridade",
        "## 7. Falhas, recuperação e observabilidade",
    ):
        assert heading in design
    assert "nenhum workflow de worker" in design
    assert "chamadas externas a provedores desligadas" in design
    assert "Não executar código gerado" in design


def test_worker_schedule_is_gated_after_manual_observation():
    design = DESIGN.read_text(encoding="utf-8")
    assert "`*/5 * * * *`" in design
    assert "`workflow_dispatch`" in design
    assert "primeiro disparo manual deve terminar com sucesso" in design
    assert "autorização específica de Thiago" in design



def test_queue_contract_matches_supported_statuses_and_single_active_rule():
    design = DESIGN.read_text(encoding="utf-8")
    source = QUEUE_IMPL.read_text(encoding="utf-8")
    statuses = re.search(r'VALID_STATUSES\s*=\s*\{([^}]+)\}', source)
    assert statuses is not None
    implementation_statuses = set(re.findall(r'"([a-z_]+)"', statuses.group(1)))
    assert implementation_statuses == {"pending", "in_progress", "done", "blocked"}
    for status in implementation_statuses:
        assert f"`{status}`" in design
    assert "nunca iniciar uma segunda tarefa enquanto existir outra" in design
    assert '"id", "title", "status", "created_at", "updated_at"' in source


def test_budget_contract_matches_existing_limits_and_fail_closed_behavior():
    design = DESIGN.read_text(encoding="utf-8")
    source = BUDGET_IMPL.read_text(encoding="utf-8")
    assert "calls_per_day: int = 10" in source
    assert "input_tokens_per_day: int = 12_000" in source
    assert "output_tokens_per_day: int = 2_048" in source
    assert "output_tokens_per_call: int = 512" in source
    for limit in ("10 chamadas/dia", "12.000 tokens de entrada/dia",
                  "2.048 tokens de saída/dia", "512 tokens de saída/chamada"):
        assert limit in design
    assert "reserva de tokens/chamada ocorre antes da chamada externa" in design
    assert "falha/timeout não devolve reserva" in design
    assert "estado de orçamento ausente, inválido ou corrompido bloqueia chamadas" in design
    assert "nunca prompts" in design


def test_phase_one_worker_workflow_is_manual_idempotent_and_provider_free():
    workflow_dir = ROOT / ".github" / "workflows"
    worker_workflow = workflow_dir / "muso-worker.yml"
    source = worker_workflow.read_text(encoding="utf-8")
    assert "workflow_dispatch:" in source
    assert "schedule:" not in source
    assert "group: muso-worker-dry-run" in source
    assert "Check for an existing open proof PR" in source
    assert 'gh pr list --repo "$GITHUB_REPOSITORY" --state open --base main' in source
    assert 'BRANCH="worker/$TASK_ID"' in source
    assert "gh workflow run tests.yml --ref" in source
    assert "gh pr create" in source\n    assert "GitHub Actions is not permitted to create or approve pull requests" in source\n    assert "manual action required" in source\n    assert "GITHUB_STEP_SUMMARY" in source
    assert "gh pr merge" not in source
    assert "--auto" not in source
    assert "GEMINI_API_KEY" not in source
    assert "GROQ_API_KEY" not in source
    tests_workflow = (workflow_dir / "tests.yml").read_text(encoding="utf-8")
    assert "schedule:" not in tests_workflow
