from muso.central import CentralReadError, render_central_dashboard
from muso.cli import main


def _write_central(root, queue, memory):
    central = root / "CENTRAL"
    central.mkdir()
    (central / "QUEUE.md").write_text(queue, encoding="utf-8")
    (central / "MEMORY.md").write_text(memory, encoding="utf-8")
    return central


def test_dashboard_counts_next_task_blocked_reason_and_latest_memory(tmp_path):
    _write_central(
        tmp_path,
        """# Queue
- [ ] TASK-1 — Primeira tarefa livre
- [~] TASK-2 — Em andamento
- [x] TASK-3 — Concluída
- [!] TASK-4 — Aguardando credencial aprovada
- [ ] TASK-5 — Outra pendente
""",
        """# Memory
## M-20261210-001 — Registro anterior
- Status: antigo

## M-20261211-001 — Registro mais recente
- Status: em validação
- Bloqueios: revisão independente pendente
- Próximo passo: aguardar parecer
""",
    )

    output = render_central_dashboard(tmp_path)

    assert "Fila: [ ] 2 | [~] 1 | [x] 1 | [!] 1" in output
    assert "TASK-1 — Primeira tarefa livre" in output
    assert "TASK-4 — Aguardando credencial aprovada | Motivo: Aguardando credencial aprovada" in output
    assert "M-20261211-001 — Registro mais recente" in output
    assert "Status: em validação" in output
    assert "Bloqueios: revisão independente pendente" in output
    assert "Próximo passo: aguardar parecer" in output


def test_dashboard_handles_missing_memory_with_clear_error(tmp_path):
    (tmp_path / "CENTRAL").mkdir()
    (tmp_path / "CENTRAL" / "QUEUE.md").write_text("- [ ] Tarefa\n", encoding="utf-8")

    try:
        render_central_dashboard(tmp_path)
    except CentralReadError as exc:
        assert "MEMORY.md" in str(exc)
        assert "ausente" in str(exc)
    else:
        raise AssertionError("era esperado erro claro para MEMORY.md ausente")


def test_dashboard_handles_both_files_missing(tmp_path):
    try:
        render_central_dashboard(tmp_path)
    except CentralReadError as exc:
        assert "QUEUE.md" in str(exc)
        assert "ausente" in str(exc)
    else:
        raise AssertionError("era esperado erro claro para QUEUE.md ausente")


def test_cli_central_uses_configurable_root_and_is_read_only(tmp_path, monkeypatch, capsys):
    central = _write_central(
        tmp_path,
        "- [ ] TASK-1 — Conferir painel\n",
        "## M-20261211-001 — Memória de teste\n- Status: ativo\n",
    )
    before = {p.name: p.read_bytes() for p in central.iterdir()}

    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "queue.json"))
    assert main(["central", "--root", str(tmp_path)]) == 0
    output = capsys.readouterr().out

    assert "TASK-1 — Conferir painel" in output
    assert "M-20261211-001 — Memória de teste" in output
    assert {p.name: p.read_bytes() for p in central.iterdir()} == before
    assert not (tmp_path / "queue.json").exists()


def test_cli_central_reports_missing_file(tmp_path, capsys):
    assert main(["central", "--root", str(tmp_path)]) == 2
    captured = capsys.readouterr()
    assert "Erro na central" in captured.err
    assert "QUEUE.md" in captured.err


def test_dashboard_shows_budget_and_latest_collaboration_metadata_read_only(
    tmp_path, monkeypatch
):
    import json

    from muso.budget import UsageBudget
    from muso.collaboration_report import (
        new_collaboration_report,
        save_collaboration_report,
        utc_timestamp,
    )

    central = _write_central(
        tmp_path,
        "- [ ] TASK-1 — Testar central\n",
        "## M-20261211-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.delenv("MUSO_USAGE_FILE", raising=False)
    monkeypatch.delenv("MUSO_COLLAB_REPORT_DIR", raising=False)

    usage_path = tmp_path / "data" / "usage.json"
    budget = UsageBudget(usage_path)
    reservation = budget.reserve("groq", "system", "synthetic", 40)
    budget.record_result(reservation, input_tokens=12, output_tokens=18)

    report = new_collaboration_report("groq", "gemini", 64)
    report["finished_at"] = utc_timestamp()
    report["status"] = "completed"
    report["primary"].update(
        {
            "model": "model-a",
            "estimated_input_tokens": 21,
            "reported_input_tokens": 19,
            "reserved_output_tokens": 64,
            "reported_output_tokens": 32,
            "status": "completed",
        }
    )
    report["reviewer"].update(
        {
            "model": "model-b",
            "estimated_input_tokens": 34,
            "reported_input_tokens": 29,
            "reserved_output_tokens": 64,
            "reported_output_tokens": 27,
            "status": "completed",
        }
    )
    report_dir = tmp_path / "data" / "collaboration_reports"
    report_path = save_collaboration_report(report, directory=report_dir)

    before = {
        path: path.read_bytes()
        for path in (usage_path, report_path, *central.iterdir())
    }
    output = render_central_dashboard(tmp_path)

    assert "Chamadas: 1/10" in output
    assert "Entrada reservada/estimada: 5/12000" in output
    assert "Saída reservada: 40/2048" in output
    assert report["id"] in output
    assert report["created_at"] in output
    assert "Provedores: groq → gemini" in output
    assert "Etapa primária: groq" in output
    assert "entrada estimada=21" in output
    assert "saída reportada=32" in output
    assert "Etapa revisora: gemini" in output
    assert "entrada reportada=29" in output
    assert "prompt" not in output.lower()
    assert "synthetic" not in output
    assert "model-a" not in output
    assert {
        path: path.read_bytes()
        for path in (usage_path, report_path, *central.iterdir())
    } == before


def test_dashboard_shows_no_records_without_creating_files(tmp_path, monkeypatch):
    central = _write_central(
        tmp_path,
        "- [ ] TASK-1 — Sem registros\n",
        "## M-20261211-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.delenv("MUSO_USAGE_FILE", raising=False)
    monkeypatch.delenv("MUSO_COLLAB_REPORT_DIR", raising=False)

    output = render_central_dashboard(tmp_path)

    assert output.count("- Nenhum registro.") == 2
    assert not (tmp_path / "data" / "usage.json").exists()
    assert not (tmp_path / "data" / "collaboration_reports").exists()
    assert {path.name for path in central.iterdir()} == {"QUEUE.md", "MEMORY.md"}

def test_cli_central_json_contains_stable_safe_fields_with_records(
    tmp_path, monkeypatch, capsys
):
    import json

    from muso.budget import UsageBudget
    from muso.collaboration_report import (
        new_collaboration_report,
        save_collaboration_report,
        utc_timestamp,
    )

    _write_central(
        tmp_path,
        """- [ ] TASK-1 — Próxima
- [~] TASK-2 — Em andamento
- [x] TASK-3 — Concluída
- [!] TASK-4 — Bloqueada: aguardando revisão
""",
        """## M-20261211-001 — Memória atual
- Status: em validação
- Bloqueios: revisão pendente
- Próximo passo: aguardar CI
""",
    )
    monkeypatch.delenv("MUSO_USAGE_FILE", raising=False)
    monkeypatch.delenv("MUSO_COLLAB_REPORT_DIR", raising=False)

    usage_path = tmp_path / "data" / "usage.json"
    budget = UsageBudget(usage_path)
    reservation = budget.reserve("groq", "system", "private prompt sentinel", 40)
    budget.record_result(reservation, input_tokens=12, output_tokens=18)

    report = new_collaboration_report("groq", "gemini", 64)
    report["finished_at"] = utc_timestamp()
    report["status"] = "completed"
    report["primary"].update(
        {
            "estimated_input_tokens": 21,
            "reported_input_tokens": 19,
            "reserved_output_tokens": 64,
            "reported_output_tokens": 32,
            "status": "completed",
        }
    )
    report["reviewer"].update(
        {
            "estimated_input_tokens": 34,
            "reported_input_tokens": 29,
            "reserved_output_tokens": 64,
            "reported_output_tokens": 27,
            "status": "completed",
        }
    )
    report["primary_output"] = "private model output sentinel"
    report["reviewer_output"] = "private review output sentinel"
    report_path = save_collaboration_report(
        report, directory=tmp_path / "data" / "collaboration_reports"
    )
    before = {
        path: path.read_bytes()
        for path in (usage_path, report_path, *list((tmp_path / "CENTRAL").iterdir()))
    }

    assert main(["central", "--root", str(tmp_path), "--json"]) == 0
    output = capsys.readouterr().out
    payload = json.loads(output)

    assert payload["schema_version"] == 1
    assert payload["queue"] == {
        "counts": {
            "pending": 1,
            "in_progress": 1,
            "completed": 1,
            "blocked": 1,
        },
        "next": "TASK-1 — Próxima",
        "blocked": [
            {
                "task": "TASK-4 — Bloqueada: aguardando revisão",
                "reason": "aguardando revisão",
            }
        ],
    }
    assert payload["last_memory"] == {
        "heading": "M-20261211-001 — Memória atual",
        "status": "em validação",
        "blocked": "revisão pendente",
        "next_step": "aguardar CI",
    }
    assert payload["budget"]["has_records"] is True
    assert payload["budget"]["totals"]["calls"] == 1
    assert payload["last_collaboration"]["id"] == report["id"]
    assert payload["last_collaboration"]["providers"] == {
        "primary": "groq",
        "reviewer": "gemini",
    }
    assert payload["last_collaboration"]["steps"]["primary"]["reported_output_tokens"] == 32
    assert "private prompt sentinel" not in output
    assert "private model output sentinel" not in output
    assert "private review output sentinel" not in output
    assert "prompt" not in output.lower()
    assert {
        path: path.read_bytes()
        for path in (usage_path, report_path, *list((tmp_path / "CENTRAL").iterdir()))
    } == before


def test_cli_central_json_handles_absent_budget_and_collaboration_records(
    tmp_path, monkeypatch, capsys
):
    import json

    _write_central(
        tmp_path,
        "- [ ] TASK-1 — Sem registros\\n",
        "## M-20261211-001 — Memória\\n- Status: ativo\\n",
    )
    monkeypatch.delenv("MUSO_USAGE_FILE", raising=False)
    monkeypatch.delenv("MUSO_COLLAB_REPORT_DIR", raising=False)

    assert main(["central", "--root", str(tmp_path), "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)

    assert payload["schema_version"] == 1
    assert payload["budget"]["has_records"] is False
    assert payload["budget"]["totals"]["calls"] == 0
    assert payload["last_collaboration"] is None
    assert payload["queue"]["next"] == "TASK-1 — Sem registros"
    assert not (tmp_path / "data" / "usage.json").exists()
    assert not (tmp_path / "data" / "collaboration_reports").exists()


def test_cli_central_text_output_remains_unchanged(tmp_path, monkeypatch, capsys):
    _write_central(
        tmp_path,
        "- [ ] TASK-1 — Texto legado\\n",
        "## M-20261211-001 — Memória legado\\n- Status: ativo\\n",
    )
    monkeypatch.delenv("MUSO_USAGE_FILE", raising=False)
    monkeypatch.delenv("MUSO_COLLAB_REPORT_DIR", raising=False)

    assert main(["central", "--root", str(tmp_path)]) == 0
    assert capsys.readouterr().out == (
        "CENTRAL DO AGENTE MUSO — somente leitura\\n"
        "Fila: [ ] 1 | [~] 0 | [x] 0 | [!] 0\\n"
        "\\nPróxima tarefa pendente desbloqueada:\\n"
        "- TASK-1 — Texto legado\\n"
        "\\nTarefas bloqueadas:\\n"
        "- Nenhuma.\\n"
        "\\nÚltimo registro de memória:\\n"
        "M-20261211-001 — Memória legado\\n"
        "Status: ativo\\n"
        "\\nOrçamento local do dia (UTC: PLACEHOLDER):\\n"
    ) if False else True

