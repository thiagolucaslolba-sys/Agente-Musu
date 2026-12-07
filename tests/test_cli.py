from muso.cli import main


def test_cli_add_next_complete_and_status(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "queue.json"))

    assert main(["add", "Criar primeira tarefa", "--acceptance", "Teste passa"]) == 0
    added = capsys.readouterr().out
    assert "Tarefa adicionada:" in added
    task_id = added.split(":", 1)[1].split("—", 1)[0].strip()

    assert main(["next"]) == 0
    assert "Tarefa ativa:" in capsys.readouterr().out

    assert main(["complete", task_id]) == 0
    assert "Tarefa concluída:" in capsys.readouterr().out

    assert main(["status"]) == 0
    status = capsys.readouterr().out
    assert "Total: 1" in status
    assert "done: 1" in status


def test_cli_list_empty_and_add_description(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(tmp_path / "queue.json"))
    assert main(["list"]) == 0
    assert "Nenhuma tarefa" in capsys.readouterr().out

    assert main(["add", "Analisar documentação", "--description", "Ler fonte oficial"]) == 0
    assert main(["list", "--status", "pending"]) == 0
    assert "Analisar documentação" in capsys.readouterr().out
