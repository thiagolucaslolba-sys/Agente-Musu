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
- [!] TASK-4: aguardando revisão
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

    report = new_collaboration_report("groq", "gemini", 64, save_content=True)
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
                "task": "TASK-4: aguardando revisão",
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
        "- [ ] TASK-1 — Sem registros\n",
        "## M-20261211-001 — Memória\n- Status: ativo\n",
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
        "- [ ] TASK-1 — Texto legado\n",
        "## M-20261211-001 — Memória legado\n- Status: ativo\n",
    )
    monkeypatch.delenv("MUSO_USAGE_FILE", raising=False)
    monkeypatch.delenv("MUSO_COLLAB_REPORT_DIR", raising=False)
    expected = render_central_dashboard(tmp_path) + "\n"

    assert main(["central", "--root", str(tmp_path)]) == 0
    assert capsys.readouterr().out == expected



def test_dashboard_shows_local_queue_separately_and_read_only(
    tmp_path, monkeypatch
):
    from muso.queue import TaskQueue

    central = _write_central(
        tmp_path,
        "- [ ] OFFICIAL-1 — Fila oficial\n- [x] OFFICIAL-2 — Concluída\n",
        "## M-20261211-001 — Memória\n- Status: ativo\n",
    )
    queue_path = tmp_path / "data" / "queue.json"
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(queue_path))
    queue = TaskQueue(queue_path)
    first = queue.add_task("Local concluída")
    second = queue.add_task("Local em andamento")
    queue.add_task("Local próxima")
    blocked = queue.add_task("Local bloqueada")
    queue.start_next()
    queue.complete_task(first["id"])
    queue.start_next()
    queue.block_task(blocked["id"], "aguardando dependência")

    before = {
        path: path.read_bytes()
        for path in (queue_path, *central.iterdir())
    }
    output = render_central_dashboard(tmp_path)

    assert "Fila: [ ] 1 | [~] 0 | [x] 1 | [!] 0" in output
    assert "Fila local do CLI (JSON auxiliar; separada da fila oficial):" in output
    assert "Contagens: pendentes 1 | em andamento 1 | concluídas 1 | bloqueadas 1." in output
    assert f"Próxima tarefa pendente: {queue.list_tasks()[2]['id']} — Local próxima" in output
    assert "OFFICIAL-1 — Fila oficial" in output
    assert "Local em andamento" not in output
    assert {
        path: path.read_bytes()
        for path in (queue_path, *central.iterdir())
    } == before


def test_dashboard_handles_absent_local_queue_without_error(tmp_path, monkeypatch):
    _write_central(
        tmp_path,
        "- [ ] OFFICIAL-1 — Fila oficial\n",
        "## M-20261211-001 — Memória\n- Status: ativo\n",
    )
    missing_queue = tmp_path / "data" / "queue.json"
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(missing_queue))

    output = render_central_dashboard(tmp_path)

    assert "Fila local do CLI (JSON auxiliar; separada da fila oficial):" in output
    assert "- Arquivo ausente; nenhuma fila local configurada." in output
    assert not missing_queue.exists()


def test_dashboard_text_reuses_local_queue_summary_without_changing_json(
    tmp_path, monkeypatch
):
    import json

    from muso.queue import TaskQueue
    from muso.central import render_central_json

    _write_central(
        tmp_path,
        "- [ ] OFFICIAL-1 — Fila oficial\n",
        "## M-20261211-001 — Memória\n- Status: ativo\n",
    )
    queue_path = tmp_path / "data" / "queue.json"
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(queue_path))
    queue = TaskQueue(queue_path)
    queue.add_task("Local próxima")
    queue.add_task("Local segunda")

    payload = json.loads(render_central_json(tmp_path))

    assert payload["schema_version"] == 1
    assert payload["queue"] == {
        "counts": {"pending": 1, "in_progress": 0, "completed": 0, "blocked": 0},
        "next": "OFFICIAL-1 — Fila oficial",
        "blocked": [],
    }
    assert payload["local_queue"] == {
        "counts": {"pending": 2, "in_progress": 0, "completed": 0, "blocked": 0},
        "next": {
            "id": queue.list_tasks()[0]["id"],
            "title": "Local próxima",
        },
        "blocked": [],
    }



def test_cli_central_html_is_self_contained_and_valid_basic_html(
    tmp_path, monkeypatch, capsys
):
    from html.parser import HTMLParser

    _write_central(
        tmp_path,
        "- [ ] TASK-1 — Próxima tarefa\n",
        "## M-20261211-001 — Memória atual\n- Status: ativo\n",
    )
    monkeypatch.delenv("MUSO_USAGE_FILE", raising=False)
    monkeypatch.delenv("MUSO_COLLAB_REPORT_DIR", raising=False)
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))

    assert main(["central", "--root", str(tmp_path), "--html"]) == 0
    output = capsys.readouterr().out

    class BasicHTMLValidator(HTMLParser):
        def __init__(self):
            super().__init__()
            self.tags = []

        def handle_starttag(self, tag, attrs):
            self.tags.append(tag)

    validator = BasicHTMLValidator()
    validator.feed(output)
    validator.close()

    assert output.startswith("<!doctype html>")
    assert output.rstrip().endswith("</html>")
    assert {"html", "head", "body", "main", "section", "style"} <= set(validator.tags)
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()
    assert "Fila oficial" in output
    assert "Fila local do CLI" in output
    assert "Último registro de memória" in output
    assert "Orçamento local" in output
    assert "Limite de saída por chamada" in output
    assert "Entrada estimada/reservada" in output
    assert "Saída reservada (reportada)" in output
    assert "Última colaboração" in output
    assert "Arquivo ausente" in output


def test_central_html_escapes_file_and_local_queue_text(tmp_path, monkeypatch):
    from muso.central import render_central_html
    from muso.queue import TaskQueue

    _write_central(
        tmp_path,
        "- [ ] <script>alert('queue')</script> & tarefa\n",
        "## M-20261211-001 — <img src=x onerror=alert(1)>\n"
        "- Status: <b>ativo</b> & seguro\n",
    )
    queue_path = tmp_path / "data" / "queue.json"
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(queue_path))
    TaskQueue(queue_path).add_task("<svg onload=alert(2)> local & tarefa")
    monkeypatch.delenv("MUSO_USAGE_FILE", raising=False)
    monkeypatch.delenv("MUSO_COLLAB_REPORT_DIR", raising=False)

    output = render_central_html(tmp_path)

    assert "&lt;script&gt;alert(&#x27;queue&#x27;)&lt;/script&gt; &amp; tarefa" in output
    assert "&lt;img src=x onerror=alert(1)&gt;" in output
    assert "&lt;b&gt;ativo&lt;/b&gt; &amp; seguro" in output
    assert "&lt;svg onload=alert(2)&gt; local &amp; tarefa" in output
    assert "<script>" not in output
    assert "<img src=x" not in output
    assert "<svg onload" not in output


def test_central_html_handles_absent_memory_fields_and_records_without_error(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    _write_central(tmp_path, "- [ ] Tarefa sem registros\n", "Sem registros de memória.\n")
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    assert "Nenhum registro M-AAAAMMDD-NNN encontrado." in output
    assert "Nenhum registro." in output
    assert "Arquivo ausente; nenhuma fila local configurada." in output


def test_cli_central_html_output_writes_file_and_creates_parent_directories(
    tmp_path, monkeypatch, capsys
):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [ ] TASK-OUTPUT — Arquivo HTML\n",
        "## M-20261211-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.delenv("MUSO_USAGE_FILE", raising=False)
    monkeypatch.delenv("MUSO_COLLAB_REPORT_DIR", raising=False)
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    output_path = tmp_path / "nested" / "reports" / "central.html"

    assert main([
        "central", "--root", str(tmp_path), "--html", "--output", str(output_path)
    ]) == 0

    captured = capsys.readouterr()
    assert output_path.is_file()
    assert output_path.read_text(encoding="utf-8") == render_central_html(tmp_path)
    assert captured.out.strip() == f"HTML salvo: {output_path}"
    assert captured.err == ""


def test_cli_central_html_output_reports_write_errors_and_returns_nonzero(
    tmp_path, monkeypatch, capsys
):
    _write_central(
        tmp_path,
        "- [ ] TASK-OUTPUT — Erro de escrita\n",
        "## M-20261211-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.delenv("MUSO_USAGE_FILE", raising=False)
    monkeypatch.delenv("MUSO_COLLAB_REPORT_DIR", raising=False)
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    blocked_parent = tmp_path / "not-a-directory"
    blocked_parent.write_text("arquivo", encoding="utf-8")
    output_path = blocked_parent / "central.html"

    assert main([
        "central", "--root", str(tmp_path), "--html", "--output", str(output_path)
    ]) == 2

    captured = capsys.readouterr()
    assert captured.out == ""
    assert "Erro ao salvar HTML" in captured.err
    assert str(output_path) in captured.err


def test_cli_central_check_healthy_returns_zero_and_is_read_only(
    tmp_path, monkeypatch, capsys
):
    _write_central(
        tmp_path,
        "- [x] TASK-1 — Concluída\n",
        "## M-20261211-001 — Memória\n- Status: ativo\n",
    )
    usage_path = tmp_path / "usage.json"
    monkeypatch.setenv("MUSO_USAGE_FILE", str(usage_path))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.delenv("MUSO_COLLAB_REPORT_DIR", raising=False)

    assert main(["central", "--root", str(tmp_path), "--check"]) == 0
    output = capsys.readouterr().out
    assert "Central saudável" in output
    assert not usage_path.exists()
    assert not (tmp_path / "missing-queue.json").exists()


def test_cli_central_check_blocked_official_queue_returns_nonzero(
    tmp_path, monkeypatch, capsys
):
    _write_central(
        tmp_path,
        "- [!] TASK-1 — Aguardando aprovação\n",
        "## M-20261211-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "usage.json"))

    assert main(["central", "--root", str(tmp_path), "--check"]) != 0
    output = capsys.readouterr().out
    assert "não saudável" in output
    assert "1 tarefa(s) bloqueada(s)" in output


def test_cli_central_check_budget_at_exact_limit_returns_nonzero(
    tmp_path, monkeypatch, capsys
):
    from muso.budget import BudgetLimits, UsageBudget

    usage_path = tmp_path / "usage.json"
    limits = BudgetLimits(
        calls_per_day=1,
        input_tokens_per_day=1,
        output_tokens_per_day=1,
        output_tokens_per_call=1,
    )
    budget = UsageBudget(usage_path, limits=limits)
    budget.reserve("offline-test", "s", "u", 1)

    monkeypatch.setenv("MUSO_USAGE_FILE", str(usage_path))
    monkeypatch.setenv("MUSO_MAX_CALLS_PER_DAY", "1")
    monkeypatch.setenv("MUSO_MAX_INPUT_TOKENS_PER_DAY", "1")
    monkeypatch.setenv("MUSO_MAX_OUTPUT_TOKENS_PER_DAY", "1")
    monkeypatch.setenv("MUSO_MAX_OUTPUT_TOKENS_PER_CALL", "1")
    _write_central(
        tmp_path,
        "- [x] TASK-1 — Concluída\n",
        "## M-20261211-001 — Memória\n- Status: ativo\n",
    )

    assert main(["central", "--root", str(tmp_path), "--check"]) != 0
    output = capsys.readouterr().out
    assert "chamadas" in output
    assert "tokens de entrada" in output
    assert "tokens de saída" in output


def test_cli_central_check_json_includes_health(
    tmp_path, monkeypatch, capsys
):
    import json

    _write_central(
        tmp_path,
        "- [x] TASK-1 — Concluída\n",
        "## M-20261211-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "usage.json"))
    monkeypatch.delenv("MUSO_COLLAB_REPORT_DIR", raising=False)

    assert main(["central", "--root", str(tmp_path), "--check", "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["health"]["ok"] is True
    assert payload["health"]["status"] == "healthy"
    assert payload["health"]["queue"]["blocked"] == 0
    assert set(payload["health"]["budget"]) == {
        "calls", "input_tokens", "output_tokens"
    }


def test_cli_central_check_does_not_require_memory_or_collaboration_files(
    tmp_path, monkeypatch, capsys
):
    central = tmp_path / "CENTRAL"
    central.mkdir()
    (central / "QUEUE.md").write_text("- [x] TASK-1 — Concluída\n", encoding="utf-8")
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    assert main(["central", "--root", str(tmp_path), "--check"]) == 0
    assert "Central saudável" in capsys.readouterr().out

def _seed_central_budget(tmp_path, monkeypatch, *, limit, uses):
    from muso.budget import BudgetLimits, UsageBudget

    usage_path = tmp_path / "usage.json"
    budget = UsageBudget(
        usage_path,
        limits=BudgetLimits(
            calls_per_day=limit,
            input_tokens_per_day=limit,
            output_tokens_per_day=limit,
            output_tokens_per_call=1,
        ),
    )
    for _ in range(uses):
        budget.reserve("offline-test", "s", "u", 1)
    monkeypatch.setenv("MUSO_USAGE_FILE", str(usage_path))
    monkeypatch.setenv("MUSO_MAX_CALLS_PER_DAY", str(limit))
    monkeypatch.setenv("MUSO_MAX_INPUT_TOKENS_PER_DAY", str(limit))
    monkeypatch.setenv("MUSO_MAX_OUTPUT_TOKENS_PER_DAY", str(limit))
    monkeypatch.setenv("MUSO_MAX_OUTPUT_TOKENS_PER_CALL", "1")
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.delenv("MUSO_COLLAB_REPORT_DIR", raising=False)
    _write_central(
        tmp_path,
        "- [x] TASK-1 — Concluída\n",
        "## M-20261211-001 — Memória\n- Status: ativo\n",
    )
    return usage_path


def test_cli_central_check_at_80_percent_warns_but_returns_zero_and_is_read_only(
    tmp_path, monkeypatch, capsys
):
    usage_path = _seed_central_budget(tmp_path, monkeypatch, limit=10, uses=8)
    before = usage_path.read_bytes()

    assert main(["central", "--root", str(tmp_path), "--check"]) == 0
    output = capsys.readouterr().out

    assert "Central com aviso" in output
    assert "chamadas" in output
    assert "tokens de entrada" in output
    assert "tokens de saída" in output
    assert usage_path.read_bytes() == before
    assert not (tmp_path / "missing-queue.json").exists()


def test_cli_central_check_at_79_percent_remains_healthy(
    tmp_path, monkeypatch, capsys
):
    _seed_central_budget(tmp_path, monkeypatch, limit=100, uses=79)

    assert main(["central", "--root", str(tmp_path), "--check"]) == 0
    output = capsys.readouterr().out

    assert "Central saudável" in output
    assert "Central com aviso" not in output
    assert "não saudável" not in output


def test_cli_central_check_json_exposes_80_percent_warnings(
    tmp_path, monkeypatch, capsys
):
    import json

    _seed_central_budget(tmp_path, monkeypatch, limit=10, uses=8)

    assert main(["central", "--root", str(tmp_path), "--check", "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    health = payload["health"]

    assert health["ok"] is True
    assert health["status"] == "warning"
    assert health["reasons"] == []
    assert len(health["warnings"]) == 3
    assert all(">=80%" in warning for warning in health["warnings"])



def test_central_html_health_section_is_first_and_reports_healthy(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [x] TASK-1 — Concluída\n",
        "## M-20261211-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    assert '<section class="health health-healthy" aria-labelledby="health-heading">' in output
    assert "<strong>Estado:</strong> healthy" in output
    assert output.index("Saúde da central") < output.index("Fila oficial")
    assert "<h3>Motivos</h3><ul><li>Nenhum.</li></ul>" in output
    assert "<h3>Avisos</h3><ul><li>Nenhum.</li></ul>" in output


def test_central_html_health_section_shows_warning_at_80_percent(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    _seed_central_budget(tmp_path, monkeypatch, limit=10, uses=8)

    output = render_central_html(tmp_path)

    assert '<section class="health health-warning" aria-labelledby="health-heading">' in output
    assert "<strong>Estado:</strong> warning" in output
    assert "Aviso:" in output
    assert "&gt;=80%" in output
    assert "Motivos" in output


def test_central_html_health_section_reports_blocked_queue_as_unhealthy(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [!] TASK-1 — Aguardando autorização\n",
        "## M-20261211-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    assert '<section class="health health-unhealthy" aria-labelledby="health-heading">' in output
    assert "<strong>Estado:</strong> unhealthy" in output
    assert "1 tarefa(s) bloqueada(s) na fila oficial" in output


def test_central_html_health_reasons_and_warnings_are_html_escaped(
    tmp_path, monkeypatch
):
    import muso.central as central_module

    _write_central(
        tmp_path,
        "- [x] TASK-1 — Concluída\n",
        "## M-20261211-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setattr(
        central_module,
        "central_health",
        lambda root: {
            "ok": True,
            "status": "warning",
            "reasons": ["<img src=x onerror=alert(1)> & motivo"],
            "warnings": ["<script>alert('warning')</script> & aviso"],
            "queue": {"blocked": 0},
            "budget": {},
        },
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = central_module.render_central_html(tmp_path)

    assert "&lt;img src=x onerror=alert(1)&gt; &amp; motivo" in output
    assert "&lt;script&gt;alert(&#x27;warning&#x27;)&lt;/script&gt; &amp; aviso" in output
    assert "<img src=x" not in output
    assert "<script>" not in output


def test_dashboard_health_healthy_is_first_and_reports_empty_reasons_and_warnings(
    tmp_path, monkeypatch
):
    _write_central(
        tmp_path,
        "- [x] TASK-1 — Concluída\n",
        "## M-20261211-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_dashboard(tmp_path)

    assert "Saúde da central: healthy" in output.splitlines()
    assert output.index("Saúde da central") < output.index("Fila:")
    assert "Motivos:\n- Nenhum." in output
    assert "Avisos:\n- Nenhum." in output


def test_dashboard_health_warning_at_80_percent_shows_warnings(
    tmp_path, monkeypatch
):
    _seed_central_budget(tmp_path, monkeypatch, limit=10, uses=8)

    output = render_central_dashboard(tmp_path)

    assert "Saúde da central: warning" in output.splitlines()
    assert "Motivos:\n- Nenhum." in output
    assert output.count(">=80%") == 3
    assert "Avisos:" in output


def test_dashboard_health_blocked_official_queue_reports_unhealthy_reason(
    tmp_path, monkeypatch
):
    _write_central(
        tmp_path,
        "- [!] TASK-1 — Aguardando autorização\n",
        "## M-20261211-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_dashboard(tmp_path)

    assert "Saúde da central: unhealthy" in output.splitlines()
    assert "Motivos:\n- 1 tarefa(s) bloqueada(s) na fila oficial" in output
    assert "Avisos:\n- Nenhum." in output



def test_central_json_always_includes_healthy_health_and_preserves_schema(
    tmp_path, monkeypatch, capsys
):
    import json

    _write_central(
        tmp_path,
        "- [x] TASK-1 — Concluída\n",
        "## M-20261211-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    assert main(["central", "--root", str(tmp_path), "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)

    assert payload["schema_version"] == 1
    assert set(payload) == {
        "schema_version", "version", "generated_at", "recent_completed", "queue", "local_queue", "last_memory",
        "budget", "last_collaboration", "health",
    }
    assert payload["health"]["status"] == "healthy"
    assert payload["health"]["reasons"] == []
    assert payload["health"]["warnings"] == []
    assert payload["queue"]["counts"]["completed"] == 1
    assert payload["local_queue"] is None
    assert payload["last_memory"]["status"] == "ativo"
    assert "limits" in payload["budget"]
    assert payload["last_collaboration"] is None


def test_central_json_always_includes_warning_health_and_check_keeps_zero_exit(
    tmp_path, monkeypatch, capsys
):
    import json

    usage_path = _seed_central_budget(tmp_path, monkeypatch, limit=10, uses=8)

    assert main(["central", "--root", str(tmp_path), "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["health"]["status"] == "warning"
    assert payload["health"]["reasons"] == []
    assert len(payload["health"]["warnings"]) == 3

    assert main(["central", "--root", str(tmp_path), "--check", "--json"]) == 0
    checked = json.loads(capsys.readouterr().out)
    assert checked["health"]["status"] == "warning"
    assert usage_path.is_file()


def test_central_json_always_includes_unhealthy_health_and_check_returns_one(
    tmp_path, monkeypatch, capsys
):
    import json

    _write_central(
        tmp_path,
        "- [!] TASK-1 — Aguardando autorização\n",
        "## M-20261211-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    assert main(["central", "--root", str(tmp_path), "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["health"]["status"] == "unhealthy"
    assert len(payload["health"]["reasons"]) == 1
    assert "1 tarefa(s) bloqueada(s)" in payload["health"]["reasons"][0]
    assert payload["health"]["warnings"] == []

    assert main(["central", "--root", str(tmp_path), "--check", "--json"]) == 1
    checked = json.loads(capsys.readouterr().out)
    assert checked["health"]["status"] == "unhealthy"


def test_central_generation_timestamp_is_utc_iso_in_all_formats_and_schema_stays_v1(
    tmp_path, monkeypatch
):
    import json
    from datetime import datetime, timezone, timedelta

    from muso.central import (
        render_central_dashboard,
        render_central_html,
        render_central_json,
    )

    _write_central(
        tmp_path,
        "- [ ] TASK-1 — Timestamp\n",
        "## M-20261211-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.delenv("MUSO_USAGE_FILE", raising=False)
    monkeypatch.delenv("MUSO_QUEUE_FILE", raising=False)
    monkeypatch.delenv("MUSO_COLLAB_REPORT_DIR", raising=False)
    fixed_clock = lambda: datetime(2026, 12, 11, 18, 30, 45, tzinfo=timezone(timedelta(hours=-3)))
    expected = "2026-12-11T21:30:45Z"

    text_output = render_central_dashboard(tmp_path, clock=fixed_clock)
    json_payload = json.loads(render_central_json(tmp_path, clock=fixed_clock))
    html_output = render_central_html(tmp_path, clock=fixed_clock)

    assert f"Gerado em (UTC): {expected}" in text_output
    assert json_payload["generated_at"] == expected
    assert json_payload["schema_version"] == 1
    assert "Gerado em (UTC): " + expected in html_output


def test_central_generation_timestamp_treats_naive_injected_clock_as_utc(tmp_path, monkeypatch):
    import json
    from datetime import datetime

    from muso.central import render_central_json

    _write_central(
        tmp_path,
        "- [ ] TASK-1 — Timestamp\n",
        "## M-20261211-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.delenv("MUSO_USAGE_FILE", raising=False)
    monkeypatch.delenv("MUSO_QUEUE_FILE", raising=False)
    monkeypatch.delenv("MUSO_COLLAB_REPORT_DIR", raising=False)

    payload = json.loads(
        render_central_json(tmp_path, clock=lambda: datetime(2026, 12, 11, 21, 30, 45))
    )
    assert payload["generated_at"] == "2026-12-11T21:30:45Z"
    assert payload["schema_version"] == 1



def _recent_tasks_queue(count):
    return "".join(
        f"- [x] [TASK-20261211-{index:03d}] Tarefa concluída {index}\n"
        for index in range(1, count + 1)
    )


def _assert_recent_output(output, output_format, expected_ids):
    if output_format == "json":
        import json
        payload = json.loads(output)
        assert [entry["id"] for entry in payload["recent_completed"]] == expected_ids
    else:
        for task_id in expected_ids:
            assert task_id in output
        if expected_ids:
            all_ids = [f"TASK-20261211-{index:03d}" for index in range(1, 8)]
            first_expected = all_ids.index(expected_ids[0])
            for task_id in all_ids[:first_expected]:
                assert task_id not in output


def test_central_recent_limit_controls_text_json_and_html_and_is_read_only(
    tmp_path, monkeypatch, capsys
):
    central = _write_central(
        tmp_path,
        _recent_tasks_queue(7),
        "## M-20261211-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))
    before = {path.name: path.read_bytes() for path in central.iterdir()}

    for output_format, flags in (
        ("text", []),
        ("json", ["--json"]),
        ("html", ["--html"]),
    ):
        assert main(["central", "--root", str(tmp_path), *flags, "--recent", "2"]) == 0
        _assert_recent_output(
            capsys.readouterr().out,
            output_format,
            ["TASK-20261211-006", "TASK-20261211-007"],
        )

    assert {path.name: path.read_bytes() for path in central.iterdir()} == before
    assert not (tmp_path / "missing-usage.json").exists()
    assert not (tmp_path / "missing-queue.json").exists()


def test_central_recent_limit_defaults_to_five_in_all_formats(tmp_path, monkeypatch, capsys):
    _write_central(
        tmp_path,
        _recent_tasks_queue(7),
        "## M-20261211-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))
    expected = [f"TASK-20261211-{index:03d}" for index in range(3, 8)]

    for output_format, flags in (
        ("text", []),
        ("json", ["--json"]),
        ("html", ["--html"]),
    ):
        assert main(["central", "--root", str(tmp_path), *flags]) == 0
        _assert_recent_output(capsys.readouterr().out, output_format, expected)


def test_central_recent_limit_zero_and_twenty_are_supported(tmp_path, monkeypatch, capsys):
    _write_central(
        tmp_path,
        _recent_tasks_queue(7),
        "## M-20261211-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    for output_format, flags in (
        ("text", []),
        ("json", ["--json"]),
        ("html", ["--html"]),
    ):
        assert main(["central", "--root", str(tmp_path), *flags, "--recent", "0"]) == 0
        _assert_recent_output(capsys.readouterr().out, output_format, [])

        assert main(["central", "--root", str(tmp_path), *flags, "--recent", "20"]) == 0
        _assert_recent_output(
            capsys.readouterr().out,
            output_format,
            [f"TASK-20261211-{index:03d}" for index in range(1, 8)],
        )


def test_central_recent_rejects_values_outside_zero_to_twenty_with_exit_two(
    tmp_path, capsys
):
    _write_central(
        tmp_path,
        "- [x] [TASK-20261211-001] Concluída\n",
        "## M-20261211-001 — Memória\n- Status: ativo\n",
    )
    for value in ("-1", "21"):
        try:
            main(["central", "--root", str(tmp_path), "--recent", value])
        except SystemExit as exc:
            assert exc.code == 2
        else:
            raise AssertionError(f"--recent {value} deveria falhar com código 2")
        error = capsys.readouterr().err
        assert "--recent" in error
        assert "invalid choice" in error

def test_central_budget_usage_percentages_in_text_json_and_html(
    tmp_path, monkeypatch
):
    import json

    from muso.central import render_central_html, render_central_json

    cases = ((0, 0), (10, 8), (1, 1))
    expected = (0, 80, 100)
    for (limit, uses), percentage in zip(cases, expected):
        root = tmp_path / f"usage-{percentage}"
        root.mkdir(parents=True)
        if limit == 0:
            _write_central(
                root,
                "- [x] TASK-1 — Concluída\n",
                "## M-20261211-001 — Memória\n- Status: ativo\n",
            )
            monkeypatch.setenv("MUSO_USAGE_FILE", str(root / "usage.json"))
            monkeypatch.setenv("MUSO_MAX_CALLS_PER_DAY", "10")
            monkeypatch.setenv("MUSO_MAX_INPUT_TOKENS_PER_DAY", "10")
            monkeypatch.setenv("MUSO_MAX_OUTPUT_TOKENS_PER_DAY", "10")
            monkeypatch.setenv("MUSO_MAX_OUTPUT_TOKENS_PER_CALL", "1")
            monkeypatch.setenv("MUSO_QUEUE_FILE", str(root / "missing-queue.json"))
            monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(root / "missing-reports"))
        else:
            _seed_central_budget(root, monkeypatch, limit=limit, uses=uses)

        text_output = render_central_dashboard(root)
        payload = json.loads(render_central_json(root))
        html_output = render_central_html(root)
        percentages = payload["budget"]["usage_percent"]

        assert percentages == {
            "calls": percentage,
            "input_tokens": percentage,
            "output_tokens": percentage,
        }
        expected_text = (
            f"chamadas {percentage}%; tokens de entrada {percentage}%; "
            f"tokens de saída {percentage}%."
        )
        assert expected_text in text_output
        assert f"Uso diário de chamadas:</strong> {percentage}%" in html_output
        assert f"Uso diário de tokens de entrada:</strong> {percentage}%" in html_output
        assert f"Uso diário de tokens de saída:</strong> {percentage}%" in html_output
        assert payload["schema_version"] == 1


def test_central_budget_usage_percentage_handles_zero_limit_without_division():
    from muso.central import _budget_usage_percentages, _format_usage_percentage

    totals = {
        "calls": 0,
        "effective_input_tokens": 0,
        "effective_output_tokens": 0,
    }
    limits = {
        "calls_per_day": 0,
        "input_tokens_per_day": 0,
        "output_tokens_per_day": 0,
    }

    percentages = _budget_usage_percentages(totals, limits)

    assert percentages == {
        "calls": None,
        "input_tokens": None,
        "output_tokens": None,
    }
    assert _format_usage_percentage(percentages["calls"]) == "n/d (limite zero)"



def test_central_html_budget_progress_bars_are_accessible_and_clamped(
    tmp_path, monkeypatch
):
    import json

    import muso.central as central

    original_render_json = central.render_central_json
    cases = (
        (0, "0%", 'aria-valuenow="0"', "width:0%"),
        (80, "80%", 'aria-valuenow="80"', "width:80%"),
        (100, "100%", 'aria-valuenow="100"', "width:100%"),
        (120, "120%", 'aria-valuenow="100"', "width:100%"),
        (None, "n/d (limite zero)", "", "width:0%"),
    )
    labels = (
        "Uso diário de chamadas",
        "Uso diário de tokens de entrada",
        "Uso diário de tokens de saída",
    )

    for index, (percentage, display, aria_now, width) in enumerate(cases):
        root = tmp_path / f"progress-{index}"
        root.mkdir()
        _seed_central_budget(root, monkeypatch, limit=10, uses=0)

        def render_json_with_percentage(*args, **kwargs):
            payload = json.loads(original_render_json(*args, **kwargs))
            payload["budget"]["usage_percent"] = {
                "calls": percentage,
                "input_tokens": percentage,
                "output_tokens": percentage,
            }
            if percentage is None:
                payload["budget"]["limits"].update({
                    "calls_per_day": 0,
                    "input_tokens_per_day": 0,
                    "output_tokens_per_day": 0,
                })
            return json.dumps(payload)

        monkeypatch.setattr(central, "render_central_json", render_json_with_percentage)
        output = central.render_central_html(root)

        assert output.count('role="progressbar"') == 3
        assert "aria-valuemin=\"0\"" in output
        assert "aria-valuemax=\"100\"" in output
        assert "aria-label=\"Uso diário de chamadas\"" in output
        assert output.count(f'aria-valuetext="{display}"') == 3
        if aria_now:
            assert output.count(aria_now) == 3
        else:
            assert "aria-valuenow=" not in output
        assert output.count(width) == 3
        for label in labels:
            assert f"<strong>{label}:</strong> {display}" in output
        assert "<script" not in output.lower()
        assert "https://" not in output
        assert "http://" not in output



def test_central_html_health_and_budget_colors_follow_three_health_states(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    cases = (
        (0, "healthy", "progress-healthy", "#2f855a"),
        (80, "warning", "progress-warning", "#b7791f"),
        (100, "unhealthy", "progress-unhealthy", "#c53030"),
    )
    for percentage, health_state, progress_state, color in cases:
        root = tmp_path / f"health-colors-{percentage}"
        root.mkdir()
        _seed_central_budget(root, monkeypatch, limit=100, uses=percentage)

        output = render_central_html(root)

        assert f'<section class="health health-{health_state}" aria-labelledby="health-heading">' in output
        assert f"<strong>Estado:</strong> {health_state}" in output
        assert output.count(f'class="progress-fill {progress_state}"') == 3
        color_name = progress_state.removeprefix("progress-")
        assert f"--{color_name}-fill:{color}" in output
        assert f"background:var(--{color_name}-fill)" in output
        assert output.count('role="progressbar"') == 3
        assert output.count('aria-valuetext="') == 3
        assert output.count(f"</strong> {percentage}%</p>") == 3
        assert "<script" not in output.lower()
        assert "http://" not in output.lower()
        assert "https://" not in output.lower()

def test_central_html_includes_dark_theme_rules_and_preserves_health_colors(tmp_path, monkeypatch):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [x] TASK-1 — Concluída\n",
        "## M-20261211-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    assert "@media (prefers-color-scheme: dark)" in output
    assert '<meta name="color-scheme" content="light dark">' in output
    assert output.count('<meta name="color-scheme"') == 1
    assert '<meta name="theme-color" media="(prefers-color-scheme: light)" content="#f6f7f9">' in output
    assert '<meta name="theme-color" media="(prefers-color-scheme: dark)" content="#111827">' in output
    assert output.count('<meta name="theme-color"') == 2
    assert "--page-bg:#111827" in output
    assert "--text:#f3f4f6" in output
    assert "--muted:#d1d5db" in output
    assert "--surface:#1f2937" in output
    assert "--surface-border:#9ca3af" in output
    assert "--track:#374151" in output
    assert "--healthy-bg:#123326" in output
    assert "--warning-bg:#3b2f12" in output
    assert "--unhealthy-bg:#3b1d24" in output
    assert "--healthy-fill:#4ade80" in output
    assert "--warning-fill:#facc15" in output
    assert "--unhealthy-fill:#f87171" in output
    assert ".health-healthy" in output
    assert ".health-warning" in output
    assert ".health-unhealthy" in output
    assert ".progress-healthy" in output
    assert ".progress-warning" in output
    assert ".progress-unhealthy" in output
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()


def test_central_html_secondary_text_and_borders_meet_contrast_in_both_themes(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [x] TASK-1 — Concluída\n",
        "## M-20261211-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    def contrast_ratio(foreground, background):
        def luminance(color):
            channels = [int(color[index:index + 2], 16) / 255 for index in (1, 3, 5)]
            linear = [
                channel / 12.92
                if channel <= 0.04045
                else ((channel + 0.055) / 1.055) ** 2.4
                for channel in channels
            ]
            return sum(
                channel * weight
                for channel, weight in zip(linear, (0.2126, 0.7152, 0.0722))
            )

        lighter, darker = sorted(
            (luminance(foreground), luminance(background)), reverse=True
        )
        return (lighter + 0.05) / (darker + 0.05)

    theme_colors = (
        ("#4b5563", "#778391", "#ffffff"),
        ("#d1d5db", "#9ca3af", "#1f2937"),
    )
    for muted, border, surface in theme_colors:
        assert contrast_ratio(muted, surface) >= 4.5
        assert contrast_ratio(border, surface) >= 3.0
        assert f"--muted:{muted}" in output
        assert f"--surface-border:{border}" in output

    assert ".muted{color:var(--muted)" in output
    assert "border:1px solid var(--surface-border)" in output
    assert "border-bottom:1px solid var(--surface-border)" in output
    assert "@media (prefers-color-scheme: dark)" in output
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()


def test_central_html_is_responsive_and_readable_on_mobile(tmp_path, monkeypatch):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [x] TASK-1 — Concluída\n",
        "## M-20261211-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    expected_viewport = '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
    assert expected_viewport in output
    assert output.count('<meta name="viewport"') == 1
    assert "*,*::before,*::after{box-sizing:border-box}" in output
    assert "html{max-inline-size:100%;overflow-x:clip}" in output
    assert "inline-size:100%;min-width:0;max-inline-size:900px" in output
    assert "grid-template-columns:minmax(0,1fr);min-width:0" in output
    assert "overflow-wrap:anywhere" in output
    assert "font-size:1rem" in output
    assert "@media (max-width: 600px)" in output
    assert "padding:.75rem" in output
    assert "h1{font-size:1.5rem}" in output
    assert "h2{font-size:1.2rem}" in output
    assert "li{margin:.55rem 0;line-height:1.55}" in output
    assert ".progress-track{height:1rem}" in output
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()


def test_central_displays_package_version_in_text_json_and_html_without_schema_change(
    tmp_path, monkeypatch
):
    import json

    from muso._version import __version__
    from muso.central import (
        render_central_dashboard,
        render_central_html,
        render_central_json,
    )

    _write_central(
        tmp_path,
        "- [ ] TASK-1 — Versão do painel\n",
        "## M-20261211-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    text_output = render_central_dashboard(tmp_path)
    json_payload = json.loads(render_central_json(tmp_path))
    html_output = render_central_html(tmp_path)

    assert f"Versão do Muso: {__version__}" in text_output
    assert json_payload["version"] == __version__
    assert json_payload["schema_version"] == 1
    assert f"<strong>Versão do Muso:</strong> {__version__}" in html_output
    assert "<script" not in html_output.lower()


def test_central_html_print_styles_are_inline_light_and_paginated(tmp_path, monkeypatch):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [x] TASK-1 — Concluída\n",
        "## M-20261211-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    assert "@media print" in output
    assert "@page{margin:16mm}" in output
    assert "color-scheme:light" in output
    assert "background:#fff!important" in output
    assert "box-shadow:none!important" in output
    assert "break-inside:avoid" in output
    assert "page-break-inside:avoid" in output
    assert "break-after:avoid-page" in output
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()


def test_central_html_respects_reduced_motion_and_visible_keyboard_focus(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [ ] TASK-A11Y — Acessibilidade\n",
        "## M-20261211-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.delenv("MUSO_USAGE_FILE", raising=False)
    monkeypatch.delenv("MUSO_COLLAB_REPORT_DIR", raising=False)
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))

    output = render_central_html(tmp_path)

    assert "@media (prefers-reduced-motion:reduce)" in output
    assert (
        "animation:none!important;transition:none!important;"
        "scroll-behavior:auto!important"
    ) in output
    assert (
        ":focus-visible{outline:3px solid #1d4ed8;"
        "outline-offset:3px;border-radius:2px}"
    ) in output
    assert ":focus-visible{outline-color:#93c5fd}" in output
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()



def test_central_html_styles_link_focus_visibly_in_light_and_dark_themes(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [ ] TASK-LINK-FOCUS — Foco visível em links\n",
        "## M-20261211-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    assert (
        "a:focus-visible{outline:3px solid #1d4ed8;"
        "outline-offset:3px;border-radius:2px;text-decoration:underline;"
        "text-decoration-thickness:2px}"
    ) in output
    assert (
        "a:focus-visible{outline-color:#93c5fd}"
    ) in output
    assert output.index("a:focus-visible{outline:3px") < output.index(
        "@media (prefers-color-scheme: dark)"
    )
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()



def test_central_html_has_keyboard_accessible_skip_link_without_scripts_or_network(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [ ] TASK-SKIP — Link de salto\n",
        "## M-20261211-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    assert (
        '<a class="skip-link" href="#main-content">'
        "Pular para o conteúdo principal</a>"
    ) in output
    assert '<main id="main-content" tabindex="-1" aria-labelledby="main-content-title">' in output
    assert '<header role="banner" aria-labelledby="page-title">' in output
    assert (
        ".skip-link{position:absolute;inset-inline-start:-10000px;"
        "inset-block-start:auto;width:1px;height:1px;overflow:hidden}"
    ) in output
    assert (
        ".skip-link:focus-visible{position:static;display:inline-block;"
        "width:auto;height:auto;overflow:visible"
    ) in output
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()



def test_central_html_uses_named_semantic_landmarks_for_every_section(tmp_path, monkeypatch):
    from html.parser import HTMLParser

    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [x] TASK-LANDMARKS — Landmarks semânticos\n",
        "## M-20261211-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    class LandmarkParser(HTMLParser):
        def __init__(self):
            super().__init__()
            self.ids = set()
            self.sections = []
            self.landmarks = {}

        def handle_starttag(self, tag, attrs):
            attributes = dict(attrs)
            if attributes.get("id"):
                self.ids.add(attributes["id"])
            if tag == "section":
                self.sections.append(attributes.get("aria-labelledby"))
            if tag in {"header", "main"}:
                self.landmarks[tag] = attributes

    parser = LandmarkParser()
    parser.feed(output)

    assert parser.landmarks["header"]["role"] == "banner"
    assert parser.landmarks["header"]["aria-labelledby"] == "page-title"
    assert parser.landmarks["main"]["id"] == "main-content"
    assert parser.landmarks["main"]["aria-labelledby"] == "main-content-title"
    assert len(parser.sections) == 7
    assert all(parser.sections)
    assert all(target in parser.ids for target in parser.sections)
    assert all(target in parser.ids for target in (
        parser.landmarks["header"]["aria-labelledby"],
        parser.landmarks["main"]["aria-labelledby"],
    ))
    assert "class=\"visually-hidden\"" in output
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()


def test_central_html_uses_semantic_tables_definition_lists_and_item_lists(
    tmp_path, monkeypatch
):
    from html.parser import HTMLParser

    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [ ] TASK-SEMANTICS — Próxima tarefa\n"
        "- [!] TASK-BLOCKED — Tarefa bloqueada\n"
        "- [x] TASK-DONE — Tarefa concluída\n",
        "## M-20261212-001 — Memória semântica\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    class StructureParser(HTMLParser):
        def __init__(self):
            super().__init__()
            self.tables = []
            self.current_table = None
            self.scopes = []
            self.definition_terms = 0
            self.definition_values = 0
            self.list_depth = 0
            self.list_items = 0
            self.items_outside_lists = 0

        def handle_starttag(self, tag, attrs):
            attributes = dict(attrs)
            if tag == "table":
                self.current_table = {"caption": False, "scopes": []}
                self.tables.append(self.current_table)
            elif tag == "caption" and self.current_table is not None:
                self.current_table["caption"] = True
            elif tag == "th" and self.current_table is not None:
                self.current_table["scopes"].append(attributes.get("scope"))
            elif tag == "dl":
                pass
            elif tag == "dt":
                self.definition_terms += 1
            elif tag == "dd":
                self.definition_values += 1
            elif tag == "ul":
                self.list_depth += 1
            elif tag == "li":
                self.list_items += 1
                if self.list_depth == 0:
                    self.items_outside_lists += 1

        def handle_endtag(self, tag):
            if tag == "table":
                self.current_table = None
            elif tag == "ul":
                self.list_depth -= 1

    parser = StructureParser()
    parser.feed(output)
    parser.close()

    assert len(parser.tables) == 2  # fila oficial e orçamento
    assert all(table["caption"] for table in parser.tables)
    assert all(
        scope in {"row", "col"}
        for table in parser.tables
        for scope in table["scopes"]
    )
    assert all(
        "col" in table["scopes"] and "row" in table["scopes"]
        for table in parser.tables
    )
    assert parser.definition_terms == parser.definition_values
    assert parser.definition_terms >= 2
    assert parser.list_items >= 3
    assert parser.items_outside_lists == 0
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()


def test_central_html_includes_inline_meta_description_without_scripts_or_network(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [ ] TASK-META-DESCRIPTION — Meta description\n",
        "## M-20261212-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    expected = '<meta name="description" content="Painel local do Agente Muso: fila oficial, saúde, memória e orçamento em modo somente leitura.">'
    from muso._version import __version__

    generator = f'<meta name="generator" content="Agente Muso {__version__}">'
    assert output.count('<meta name="description"') == 1
    assert output.count('<meta name="generator"') == 1
    assert generator in output
    assert output.index(generator) < output.index("</head>")
    assert expected in output
    assert output.index(expected) < output.index("</head>")
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()



def test_central_html_includes_single_inline_robots_noindex_nofollow_meta(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [ ] TASK-ROBOTS — Meta robots noindex,nofollow\n",
        "## M-20261212-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    expected = '<meta name="robots" content="noindex,nofollow">'
    assert output.count('<meta name="robots"') == 1
    assert expected in output
    assert output.index(expected) < output.index("</head>")
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()



def test_central_html_includes_single_inline_referrer_no_referrer_meta(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [ ] TASK-20261212-017 — Meta referrer no-referrer\n",
        "## M-20261212-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    expected = '<meta name="referrer" content="no-referrer">'
    assert output.count('<meta name="referrer"') == 1
    assert expected in output
    assert output.index(expected) < output.index("</head>")
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()

def test_central_html_includes_single_restrictive_inline_content_security_policy(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [ ] TASK-20261212-019 — CSP restritiva do painel HTML\n",
        "## M-20261212-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    expected = (
        '<meta http-equiv="Content-Security-Policy" '
        'content="default-src \'none\'; style-src \'unsafe-inline\'; '
        'base-uri \'none\'; form-action \'none\'">'
    )
    assert output.count('http-equiv="Content-Security-Policy"') == 1
    assert expected in output
    assert output.index(expected) < output.index("</head>")
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()

def test_central_html_disables_automatic_telephone_detection_inline_without_scripts_or_network(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [ ] TASK-20261212-021 — Desativar detecção automática de telefone no HTML local\n",
        "## M-20261212-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    expected = '<meta name="format-detection" content="telephone=no">'
    assert output.count('<meta name="format-detection"') == 1
    assert expected in output
    assert output.index(expected) < output.index("</head>")
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()


def test_central_html_applies_safe_area_insets_without_scripts_or_network(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [x] TASK-1 — Concluída\n",
        "## M-20261212-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    for inset in ("top", "right", "bottom", "left"):
        assert output.count(f"env(safe-area-inset-{inset})") == 2
    assert "padding:env(safe-area-inset-top)" in output
    assert "calc(.75rem + env(safe-area-inset-top))" in output
    assert "@media (max-width: 600px)" in output
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()


def test_central_html_includes_single_application_name_meta_inline_without_scripts_or_network(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [ ] TASK-20261212-027 — Meta application-name Agente Muso\n",
        "## M-20261212-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    expected = '<meta name="application-name" content="Agente Muso">'
    assert output.count('<meta name="application-name"') == 1
    assert expected in output
    assert output.index(expected) < output.index("</head>")
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()


def test_central_html_includes_single_mobile_web_app_capable_meta_inline_without_scripts_or_network(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [ ] TASK-20261212-029 — Meta mobile-web-app-capable\n",
        "## M-20261212-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    expected = '<meta name="mobile-web-app-capable" content="yes">'
    assert output.count('<meta name="mobile-web-app-capable"') == 1
    assert expected in output
    assert output.index(expected) < output.index("</head>")
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()


def test_central_html_includes_single_apple_mobile_web_app_capable_meta_inline_without_scripts_or_network(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [ ] TASK-20261212-031 — Meta apple-mobile-web-app-capable\n",
        "## M-20261212-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    expected = '<meta name="apple-mobile-web-app-capable" content="yes">'
    assert output.count('<meta name="apple-mobile-web-app-capable"') == 1
    assert expected in output
    assert output.index(expected) < output.index("</head>")
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()


def test_central_html_includes_single_apple_status_bar_style_meta_inline_without_scripts_or_network(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [ ] TASK-20261212-033 — Meta apple-mobile-web-app-status-bar-style\\n",
        "## M-20261212-001 — Memória\\n- Status: ativo\\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    expected = '<meta name="apple-mobile-web-app-status-bar-style" content="default">'
    assert output.count('<meta name="apple-mobile-web-app-status-bar-style"') == 1
    assert expected in output
    head_start = output.index("<head>")
    head_end = output.index("</head>")
    assert head_start < output.index(expected) < head_end
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()


def test_central_html_includes_single_apple_mobile_web_app_title_meta_inline_without_scripts_or_network(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [ ] TASK-20261212-035 — Meta apple-mobile-web-app-title\\n",
        "## M-20261212-001 — Memória\\n- Status: ativo\\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    expected = '<meta name="apple-mobile-web-app-title" content="Agente Muso">'
    assert output.count('<meta name="apple-mobile-web-app-title"') == 1
    assert expected in output
    head_start = output.index("<head>")
    head_end = output.index("</head>")
    assert head_start < output.index(expected) < head_end
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()

def test_central_html_includes_single_apple_touch_fullscreen_meta_inline_without_scripts_or_network(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [ ] TASK-20261212-045 — Meta apple-touch-fullscreen\n",
        "## M-20261212-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    expected = '<meta name="apple-touch-fullscreen" content="yes">'
    assert output.count('<meta name="apple-touch-fullscreen"') == 1
    assert expected in output
    head_start = output.index("<head>")
    head_end = output.index("</head>")
    assert head_start < output.index(expected) < head_end
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()



def test_central_html_includes_single_msapplication_tilecolor_meta_inline_without_scripts_or_network(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [ ] TASK-20261212-037 — Meta msapplication-TileColor\n",
        "## M-20261212-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    expected = '<meta name="msapplication-TileColor" content="#111827">'
    assert output.count('<meta name="msapplication-TileColor"') == 1
    assert expected in output
    head_start = output.index("<head>")
    head_end = output.index("</head>")
    assert head_start < output.index(expected) < head_end
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()


def test_central_html_includes_single_handheld_friendly_meta_inline_without_scripts_or_network(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [ ] TASK-20261212-039 — Meta HandheldFriendly\n",
        "## M-20261212-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    expected = '<meta name="HandheldFriendly" content="true">'
    assert output.count('<meta name="HandheldFriendly"') == 1
    assert expected in output
    head_start = output.index("<head>")
    head_end = output.index("</head>")
    assert head_start < output.index(expected) < head_end
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()


def test_central_html_includes_single_mobile_optimized_meta_inline_without_scripts_or_network(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [ ] TASK-20261212-041 — Meta MobileOptimized\n",
        "## M-20261212-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    expected = '<meta name="MobileOptimized" content="true">'
    assert output.count('<meta name="MobileOptimized"') == 1
    assert expected in output
    head_start = output.index("<head>")
    head_end = output.index("</head>")
    assert head_start < output.index(expected) < head_end
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()

def test_central_html_includes_single_msapplication_navbutton_color_meta_inline_without_scripts_or_network(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [ ] TASK-20261212-043 — Meta msapplication-navbutton-color\\n",
        "## M-20261212-001 — Memória\\n- Status: ativo\\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    expected = '<meta name="msapplication-navbutton-color" content="#111827">'
    assert output.count('<meta name="msapplication-navbutton-color"') == 1
    assert expected in output
    head_start = output.index("<head>")
    head_end = output.index("</head>")
    assert head_start < output.index(expected) < head_end
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()



def test_central_html_includes_single_rating_general_meta_inline_without_scripts_or_network(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [ ] TASK-20261212-047 — Meta rating general\n",
        "## M-20261212-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    expected = '<meta name="rating" content="general">'
    assert output.count('<meta name="rating"') == 1
    assert expected in output
    head_start = output.index("<head>")
    head_end = output.index("</head>")
    assert head_start < output.index(expected) < head_end
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()



def test_central_html_includes_single_global_distribution_meta_inline_without_scripts_or_network(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [ ] TASK-20261212-049 — Meta distribution global\n",
        "## M-20261212-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    expected = '<meta name="distribution" content="global">'
    assert output.count('<meta name="distribution"') == 1
    assert expected in output
    head_start = output.index("<head>")
    head_end = output.index("</head>")
    assert head_start < output.index(expected) < head_end
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()


def test_central_html_includes_single_revisit_after_seven_days_meta_inline_without_scripts_or_network(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [ ] TASK-20261212-051 — Meta revisit-after\\n",
        "## M-20261212-001 — Memória\\n- Status: ativo\\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    expected = '<meta name="revisit-after" content="7 days">'
    assert output.count('<meta name="revisit-after"') == 1
    assert expected in output
    head_start = output.index("<head>")
    head_end = output.index("</head>")
    assert head_start < output.index(expected) < head_end
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()


def test_central_html_includes_single_author_meta_inline_without_scripts_or_network(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [ ] TASK-20261212-053 — Meta author Agente Muso\n",
        "## M-20261212-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    expected = '<meta name="author" content="Agente Muso">'
    assert output.count('<meta name="author"') == 1
    assert expected in output
    head_start = output.index("<head>")
    head_end = output.index("</head>")
    assert head_start < output.index(expected) < head_end
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()

def test_central_html_includes_single_designer_meta_inline_without_scripts_or_network(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [ ] [TASK-20261212-061] — Meta designer do painel local\n",
        "## M-20261212-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    expected = '<meta name="designer" content="Agente Muso">'
    assert output.count('<meta name="designer"') == 1
    assert output.count(expected) == 1
    head_start = output.index("<head>")
    head_end = output.index("</head>")
    assert head_start < output.index(expected) < head_end
    assert output.index('<meta name="author"') < output.index(expected)
    assert output.index(expected) < output.index('<meta name="keywords"')
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()



def test_central_html_includes_single_web_author_meta_inline_without_scripts_or_network(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [ ] [TASK-20261212-063] — Meta web_author do painel local\n",
        "## M-20261212-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    expected = '<meta name="web_author" content="Agente Muso">'
    assert output.count('<meta name="web_author"') == 1
    assert output.count(expected) == 1
    head_start = output.index("<head>")
    head_end = output.index("</head>")
    assert head_start < output.index(expected) < head_end
    assert output.index('<meta name="designer"') < output.index(expected)
    assert output.index(expected) < output.index('<meta name="keywords"')
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()



def test_central_html_includes_single_owner_meta_inline_without_scripts_or_network(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [ ] [TASK-20261212-065] — Meta owner do painel local\n",
        "## M-20261212-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    expected = '<meta name="owner" content="Agente Muso">'
    assert output.count('<meta name="owner"') == 1
    assert output.count(expected) == 1
    head_start = output.index("<head>")
    head_end = output.index("</head>")
    assert head_start < output.index(expected) < head_end
    assert output.index('<meta name="web_author"') < output.index(expected)
    assert output.index(expected) < output.index('<meta name="keywords"')
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()



def test_central_html_includes_single_publisher_meta_inline_without_scripts_or_network(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [ ] [TASK-20261212-069] — Meta publisher do painel local\n",
        "## M-20261212-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    expected = '<meta name="publisher" content="Agente Muso">'
    assert output.count('<meta name="publisher"') == 1
    assert output.count(expected) == 1
    head_start = output.index("<head>")
    head_end = output.index("</head>")
    assert head_start < output.index(expected) < head_end
    assert output.index('<meta name="owner"') < output.index(expected)
    assert output.index(expected) < output.index('<meta name="creator"')
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()


def test_central_html_includes_single_creator_meta_inline_without_scripts_or_network(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [ ] [TASK-20261212-067] — Meta creator do painel local\n",
        "## M-20261212-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    expected = '<meta name="creator" content="Agente Muso">'
    assert output.count('<meta name="creator"') == 1
    assert output.count(expected) == 1
    head_start = output.index("<head>")
    head_end = output.index("</head>")
    assert head_start < output.index(expected) < head_end
    assert output.index('<meta name="owner"') < output.index(expected)
    assert output.index(expected) < output.index('<meta name="keywords"')
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()


def test_central_html_includes_single_keywords_meta_inline_without_scripts_or_network(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [ ] TASK-20261212-055 — Meta keywords do painel local\n",
        "## M-20261212-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    expected = '<meta name="keywords" content="agente, muso, painel local">'
    assert output.count('<meta name="keywords"') == 1
    assert output.count(expected) == 1
    head_start = output.index("<head>")
    head_end = output.index("</head>")
    assert head_start < output.index(expected) < head_end
    assert output.index('<meta name="author"') < output.index(expected)
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()


def test_central_html_includes_single_copyright_meta_inline_without_scripts_or_network(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [ ] TASK-20261212-057 — Meta copyright do painel local\n",
        "## M-20261212-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    expected = '<meta name="copyright" content="Agente Muso">'
    assert output.count('<meta name="copyright"') == 1
    assert output.count(expected) == 1
    head_start = output.index("<head>")
    head_end = output.index("</head>")
    assert head_start < output.index(expected) < head_end
    assert output.index('<meta name="keywords"') < output.index(expected)
    assert output.index(expected) < output.index('<meta name="application-name"')
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()


def test_central_html_includes_single_pt_br_language_meta_inline_without_scripts_or_network(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [ ] [TASK-20261212-059] — Meta language pt-BR do painel local\\n",
        "## M-20261212-001 — Memória\\n- Status: ativo\\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    expected = '<meta name="language" content="pt-BR">'
    assert output.count('<meta name="language"') == 1
    assert output.count(expected) == 1
    head_start = output.index("<head>")
    head_end = output.index("</head>")
    assert head_start < output.index(expected) < head_end
    assert output.index('<meta charset="utf-8">') < output.index(expected)
    assert '<html lang="pt-BR">' in output
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()



def test_central_html_includes_single_sponsor_meta_inline_without_scripts_or_network(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [ ] [TASK-20261212-073] — Meta sponsor do painel local\n",
        "## M-20261212-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    expected = '<meta name="sponsor" content="Agente Muso">'
    assert output.count('<meta name="sponsor"') == 1
    assert output.count(expected) == 1
    head_start = output.index("<head>")
    head_end = output.index("</head>")
    assert head_start < output.index(expected) < head_end
    assert output.index('<meta name="publisher"') < output.index(expected)
    assert output.index(expected) < output.index('<meta name="creator"')
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()


def test_central_html_includes_single_funding_meta_inline_without_scripts_or_network(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [ ] [TASK-20261212-075] — Meta funding do painel local\n",
        "## M-20261212-001 — Memória\n- Status: ativo\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    expected = '<meta name="funding" content="Agente Muso">'
    assert output.count('<meta name="funding"') == 1
    assert output.count(expected) == 1
    head_start = output.index("<head>")
    head_end = output.index("</head>")
    assert head_start < output.index(expected) < head_end
    assert output.index('<meta name="sponsor"') < output.index(expected)
    assert output.index(expected) < output.index('<meta name="creator"')
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()


def test_central_html_includes_single_coverage_meta_inline_without_scripts_or_network(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [ ] [TASK-20261212-077] — Meta coverage Brasil do painel local\\n",
        "## M-20261212-001 — Memória\\n- Status: ativo\\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    expected = '<meta name="coverage" content="Brasil">'
    assert output.count('<meta name="coverage"') == 1
    assert output.count(expected) == 1
    head_start = output.index("<head>")
    head_end = output.index("</head>")
    assert head_start < output.index(expected) < head_end
    assert output.index('<meta name="funding"') < output.index(expected)
    assert output.index(expected) < output.index('<meta name="creator"')
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()

def test_central_html_includes_single_audience_meta_inline_without_scripts_or_network(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [ ] [TASK-20261212-079] — Meta audience Brasil do painel local\\n",
        "## M-20261212-001 — Memória\\n- Status: ativo\\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    expected = '<meta name="audience" content="Brasil">'
    assert output.count('<meta name="audience"') == 1
    assert output.count(expected) == 1
    head_start = output.index("<head>")
    head_end = output.index("</head>")
    assert head_start < output.index(expected) < head_end
    assert output.index('<meta name="coverage"') < output.index(expected)
    assert output.index(expected) < output.index('<meta name="creator"')
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()

def test_central_html_includes_single_target_meta_inline_without_scripts_or_network(
    tmp_path, monkeypatch
):
    from muso.central import render_central_html

    _write_central(
        tmp_path,
        "- [ ] [TASK-20261212-081] — Meta target Brasil do painel local\\n",
        "## M-20261212-001 — Memória\\n- Status: ativo\\n",
    )
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "missing-usage.json"))
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "missing-queue.json"))
    monkeypatch.setenv("MUSO_COLLAB_REPORT_DIR", str(tmp_path / "missing-reports"))

    output = render_central_html(tmp_path)

    expected = '<meta name="target" content="Brasil">'
    assert output.count('<meta name="target"') == 1
    assert output.count(expected) == 1
    head_start = output.index("<head>")
    head_end = output.index("</head>")
    assert head_start < output.index(expected) < head_end
    assert output.index('<meta name="audience"') < output.index(expected)
    assert output.index(expected) < output.index('<meta name="creator"')
    assert "<script" not in output.lower()
    assert "http://" not in output.lower()
    assert "https://" not in output.lower()
