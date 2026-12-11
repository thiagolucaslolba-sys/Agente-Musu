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
