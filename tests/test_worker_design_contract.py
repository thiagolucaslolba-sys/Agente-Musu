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


def test_worker_schedule_matches_thiago_local_window_and_utc_cron():
    design = DESIGN.read_text(encoding="utf-8")
    assert "America/Sao_Paulo" in design
    assert "08:00, 08:30, 09:00, 09:30, 10:00, 10:30, 11:00, 11:30, 12:00, 12:30, 13:00, 13:30, 14:00, 14:30, 15:00, 15:30, 16:00, 16:30, 17:00, 17:30, 18:00, 18:30, 19:00, 19:30 e 20:00" in design
    assert "`*/30 11-23 * * *`" in design
    assert "`workflow_dispatch`" in design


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


def test_phase_zero_does_not_add_an_active_scheduled_worker_workflow():
    workflow_dir = ROOT / ".github" / "workflows"
    worker_workflows = [
        path for path in workflow_dir.glob("*")
        if path.is_file() and path.name.lower() not in {"tests.yml"}
        and path.suffix.lower() in {".yml", ".yaml"}
    ]
    assert worker_workflows == []
    tests_workflow = (workflow_dir / "tests.yml").read_text(encoding="utf-8")
    assert "schedule:" not in tests_workflow
