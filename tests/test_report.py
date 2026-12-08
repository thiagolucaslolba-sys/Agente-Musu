import json

import pytest

from muso.report import TaskReportError, render_task_report


def _memory_record(task_id="M-20261208-009", *, evidence=None, status="concluído"):
    evidence = evidence or "commit abcdef123456; PR #9; Tests #9, run 123456789, success; 5 testes."
    return f"""## {task_id} — CICLO TESTE: relatório
- Data (UTC): 2026-12-08
- Ciclo/Tarefa: P9 / relatório por tarefa
- Objetivo: Produzir um resumo rastreável.
- Decisão: Manter a consulta local e somente leitura.
- Status: {status}
- Evidências: {evidence}
- Bloqueios: nenhum
- Próximo passo: Revisar o diff e registrar o resultado.
"""


def _queue_task(task_id="abc123def0", *, status="pending"):
    return {
        "id": task_id,
        "title": "Tarefa sintética",
        "description": "CONTEÚDO PRIVADO QUE NÃO DEVE APARECER",
        "acceptance_criteria": "CRITÉRIO PRIVADO QUE NÃO DEVE APARECER",
        "status": status,
        "created_at": "2026-12-08T00:00:00+00:00",
        "updated_at": "2026-12-08T00:10:00+00:00",
        "block_reason": "MOTIVO PRIVADO QUE NÃO DEVE APARECER",
    }


def _project(tmp_path, memory, queue=None):
    central = tmp_path / "CENTRAL"
    central.mkdir()
    (central / "MEMORY.md").write_text(memory, encoding="utf-8")
    (central / "LOG.md").write_text(
        "TEXTO NARRATIVO PRIVADO DO DIÁRIO; NÃO DEVE SER COPIADO.", encoding="utf-8"
    )
    (central / "DECISIONS.md").write_text(
        "TEXTO INTERNO DE DECISÃO; NÃO DEVE SER COPIADO.", encoding="utf-8"
    )
    queue_path = tmp_path / "data" / "queue.json"
    if queue is not None:
        queue_path.parent.mkdir()
        queue_path.write_text(json.dumps(queue), encoding="utf-8")
    return tmp_path, queue_path


def test_memory_report_includes_all_evidence_without_copying_logs(tmp_path):
    root, _ = _project(tmp_path, _memory_record())
    report = render_task_report("M-20261208-009", project_root=root)

    assert "ID: M-20261208-009" in report
    assert "Status: concluído" in report
    assert "Objetivo: Produzir um resumo rastreável." in report
    assert "Decisão: Manter a consulta local e somente leitura." in report
    assert "commit abcdef123456" in report
    assert "run 123456789" in report
    assert "LOG.md" in report and "DECISIONS.md" in report
    assert "TEXTO NARRATIVO PRIVADO" not in report
    assert "TEXTO INTERNO DE DECISÃO" not in report


def test_memory_report_preserves_multiple_commits_and_runs(tmp_path):
    evidence = "commits abcdef123, 123456abc; PR #8; runs 111111111 e 222222222; 9 testes."
    root, _ = _project(tmp_path, _memory_record(evidence=evidence))

    report = render_task_report("M-20261208-009", project_root=root)

    assert "abcdef123" in report and "123456abc" in report
    assert "111111111" in report and "222222222" in report


def test_missing_memory_id_returns_known_ids(tmp_path):
    root, _ = _project(tmp_path, _memory_record())

    with pytest.raises(TaskReportError, match="Sem registro") as exc:
        render_task_report("M-20261208-099", project_root=root)

    assert "M-20261208-009" in str(exc.value)


def test_duplicate_memory_id_fails_instead_of_merging(tmp_path):
    duplicate = _memory_record() + "\n" + _memory_record()
    root, _ = _project(tmp_path, duplicate)

    with pytest.raises(TaskReportError, match="ID duplicado"):
        render_task_report("M-20261208-009", project_root=root)



def test_unrelated_duplicate_memory_id_blocks_valid_report(tmp_path):
    duplicated = (
        _memory_record()
        + "\n"
        + _memory_record(task_id="M-20261208-010")
        + _memory_record(task_id="M-20261208-010")
    )
    root, _ = _project(tmp_path, duplicated)

    with pytest.raises(TaskReportError, match="ID duplicado na memória"):
        render_task_report("M-20261208-009", project_root=root)


def test_incomplete_memory_record_fails_closed(tmp_path):
    incomplete = "\n".join(
        line for line in _memory_record().splitlines()
        if not line.startswith("- Próximo passo:")
    )
    root, _ = _project(tmp_path, incomplete)

    with pytest.raises(TaskReportError, match="Campos ausentes"):
        render_task_report("M-20261208-009", project_root=root)


def test_duplicate_memory_field_fails_closed(tmp_path):
    malformed = _memory_record().replace(
        "- Status: concluído\n", "- Status: concluído\n- Status: bloqueado\n"
    )
    root, _ = _project(tmp_path, malformed)

    with pytest.raises(TaskReportError, match="Campo duplicado"):
        render_task_report("M-20261208-009", project_root=root)


def test_queue_report_uses_only_safe_summary_fields(tmp_path):
    root, queue_path = _project(tmp_path, _memory_record(), [_queue_task(status="blocked")])

    report = render_task_report("abc123def0", project_root=root, queue_path=queue_path)

    assert "ID da fila: abc123def0" in report
    assert "Status: bloqueada" in report
    assert "há bloqueio registrado" in report
    assert "CONTEÚDO PRIVADO" not in report
    assert "CRITÉRIO PRIVADO" not in report
    assert "MOTIVO PRIVADO" not in report


def test_missing_queue_id_lists_known_queue_and_memory_ids(tmp_path):
    root, queue_path = _project(tmp_path, _memory_record(), [_queue_task()])

    with pytest.raises(TaskReportError, match="Sem registro") as exc:
        render_task_report("ffffffffff", project_root=root, queue_path=queue_path)

    assert "abc123def0" in str(exc.value)
    assert "M-20261208-009" in str(exc.value)


def test_malformed_queue_status_fails_closed(tmp_path):
    malformed = _queue_task()
    malformed["status"] = ["pending"]
    root, queue_path = _project(tmp_path, _memory_record(), [malformed])

    with pytest.raises(TaskReportError, match="Campos inválidos"):
        render_task_report("abc123def0", project_root=root, queue_path=queue_path)



def test_queue_record_rejects_noncanonical_id(tmp_path):
    malformed = _queue_task(task_id="M-20261208-009")
    root, queue_path = _project(tmp_path, _memory_record(), [malformed])

    with pytest.raises(TaskReportError, match="Campos inválidos"):
        render_task_report("abc123def0", project_root=root, queue_path=queue_path)


def test_duplicate_queue_id_fails_closed(tmp_path):
    root, queue_path = _project(tmp_path, _memory_record(), [_queue_task(), _queue_task()])

    with pytest.raises(TaskReportError, match="ID duplicado"):
        render_task_report("abc123def0", project_root=root, queue_path=queue_path)


def test_malformed_queue_json_fails_closed_without_modifying_file(tmp_path):
    root, queue_path = _project(tmp_path, _memory_record())
    queue_path.parent.mkdir(parents=True, exist_ok=True)
    queue_path.write_text("{invalid", encoding="utf-8")
    before = queue_path.read_bytes()

    with pytest.raises(TaskReportError, match="JSON inválido"):
        render_task_report("abc123def0", project_root=root, queue_path=queue_path)

    assert queue_path.read_bytes() == before


def test_summary_mode_keeps_only_status_blockers_and_next_step(tmp_path):
    root, _ = _project(tmp_path, _memory_record())

    report = render_task_report("M-20261208-009", summary=True, project_root=root)

    assert "Status: concluído" in report
    assert "Bloqueios: nenhum" in report
    assert "Próximo passo: Revisar o diff" in report
    assert "Objetivo:" not in report
    assert "Decisão:" not in report
    assert "Evidências:" not in report



def test_report_rejects_malformed_ids_before_lookup(tmp_path):
    root, _ = _project(tmp_path, _memory_record())

    with pytest.raises(TaskReportError, match="ID inválido"):
        render_task_report("M-20261208-009\x1b[31m", project_root=root)

    with pytest.raises(TaskReportError, match="ID inválido"):
        render_task_report("../data/queue.json", project_root=root)


def test_report_removes_terminal_control_characters(tmp_path):
    evidence = "run 123456789; detalhe \x1b[31mVERMELHO\x1b[0m"
    root, _ = _project(tmp_path, _memory_record(evidence=evidence))

    report = render_task_report("M-20261208-009", project_root=root)

    assert "\x1b" not in report
    assert "VERMELHO" in report


def test_memory_report_does_not_modify_any_source_file(tmp_path):
    root, queue_path = _project(tmp_path, _memory_record(), [_queue_task()])
    source_paths = [
        root / "CENTRAL" / "MEMORY.md",
        root / "CENTRAL" / "LOG.md",
        root / "CENTRAL" / "DECISIONS.md",
        queue_path,
    ]
    before = {path: path.read_bytes() for path in source_paths}

    render_task_report("M-20261208-009", project_root=root)

    assert {path: path.read_bytes() for path in source_paths} == before



def test_multiline_memory_field_fails_closed(tmp_path):
    malformed = _memory_record().replace(
        "- Objetivo: Produzir um resumo rastreável.\n",
        "- Objetivo: Produzir um resumo rastreável.\n  continuação que não pode ser ignorada\n",
    )
    root, _ = _project(tmp_path, malformed)

    with pytest.raises(TaskReportError, match="campo multilinha"):
        render_task_report("M-20261208-009", project_root=root)


def test_unrelated_malformed_memory_record_blocks_valid_report(tmp_path):
    malformed = _memory_record() + "\n" + _memory_record(
        task_id="M-20261208-010"
    ).replace("- Status: concluído\n", "")
    root, _ = _project(tmp_path, malformed)

    with pytest.raises(TaskReportError, match="Campos ausentes"):
        render_task_report("M-20261208-009", project_root=root)


def test_unrelated_malformed_queue_record_blocks_valid_report(tmp_path):
    malformed = _queue_task(task_id="0123456789")
    malformed["status"] = "unexpected"
    root, queue_path = _project(tmp_path, _memory_record(), [_queue_task(), malformed])

    with pytest.raises(TaskReportError, match="Campos inválidos"):
        render_task_report("abc123def0", project_root=root, queue_path=queue_path)


def test_missing_memory_file_returns_clear_error(tmp_path):
    root = tmp_path / "project"
    (root / "CENTRAL").mkdir(parents=True)

    with pytest.raises(TaskReportError, match="Arquivo de memória não encontrado"):
        render_task_report("M-20261208-009", project_root=root)


def test_missing_queue_file_is_treated_as_empty_and_lists_memory_ids(tmp_path):
    root, queue_path = _project(tmp_path, _memory_record())

    with pytest.raises(TaskReportError, match="Sem registro") as exc:
        render_task_report(
            "ffffffffff",
            project_root=root,
            queue_path=queue_path.with_name("missing-queue.json"),
        )

    assert "M-20261208-009" in str(exc.value)


def test_report_truncates_long_memory_fields_for_mobile_output(tmp_path):
    evidence = "E" * 700
    root, _ = _project(tmp_path, _memory_record(evidence=evidence))

    report = render_task_report("M-20261208-009", project_root=root)
    evidence_line = next(line for line in report.splitlines() if line.startswith("Evidências:"))

    assert len(evidence_line.removeprefix("Evidências: ")) <= 600
    assert evidence_line.endswith("…")


def test_report_redacts_common_secret_shapes(tmp_path):
    evidence = "run 123456789; API_KEY=secret123456; Bearer abcdefghijkl; gsk-1234567890"
    root, _ = _project(tmp_path, _memory_record(evidence=evidence))

    report = render_task_report("M-20261208-009", project_root=root)

    assert "secret123456" not in report
    assert "abcdefghijkl" not in report
    assert "gsk-1234567890" not in report
    assert "[redigido]" in report or "[segredo redigido]" in report
