import pytest

from muso import TaskQueue, TaskQueueError


def test_add_start_complete_and_persist(tmp_path):
    queue_file = tmp_path / "state" / "queue.json"
    queue = TaskQueue(queue_file)

    created = queue.add_task(
        "Criar saudação",
        "Criar função de saudação em Python",
        "A função retorna uma saudação com o nome informado.",
    )
    assert created["status"] == "pending"
    assert created["title"] == "Criar saudação"

    started = queue.start_next()
    assert started["id"] == created["id"]
    assert started["status"] == "in_progress"

    # The queue does not start a second task while one is already active.
    second = queue.add_task("Criar calculadora")
    assert queue.start_next()["id"] == created["id"]

    completed = queue.complete_task(created["id"])
    assert completed["status"] == "done"
    assert [task["id"] for task in TaskQueue(queue_file).list_tasks()] == [
        created["id"],
        second["id"],
    ]


def test_next_task_selects_oldest_pending(tmp_path):
    queue = TaskQueue(tmp_path / "queue.json")
    first = queue.add_task("Primeira")
    second = queue.add_task("Segunda")

    assert queue.start_next()["id"] == first["id"]
    queue.complete_task(first["id"])
    assert queue.start_next()["id"] == second["id"]


def test_blank_title_is_rejected(tmp_path):
    queue = TaskQueue(tmp_path / "queue.json")
    with pytest.raises(TaskQueueError, match="título"):
        queue.add_task("   ")


def test_block_requires_reason_and_records_it(tmp_path):
    queue = TaskQueue(tmp_path / "queue.json")
    task = queue.add_task("Tarefa bloqueável")
    with pytest.raises(TaskQueueError, match="motivo"):
        queue.block_task(task["id"], "  ")

    blocked = queue.block_task(task["id"], "Aguardando aprovação")
    assert blocked["status"] == "blocked"
    assert blocked["block_reason"] == "Aguardando aprovação"


def test_cannot_complete_pending_task(tmp_path):
    queue = TaskQueue(tmp_path / "queue.json")
    task = queue.add_task("Ainda pendente")
    with pytest.raises(TaskQueueError, match="andamento"):
        queue.complete_task(task["id"])


def test_corrupt_queue_is_reported_without_overwriting(tmp_path):
    queue_file = tmp_path / "queue.json"
    queue_file.write_text("{not-json", encoding="utf-8")
    queue = TaskQueue(queue_file)

    with pytest.raises(TaskQueueError, match="JSON inválido"):
        queue.list_tasks()
    assert queue_file.read_text(encoding="utf-8") == "{not-json"


def test_invalid_status_filter_is_rejected(tmp_path):
    queue = TaskQueue(tmp_path / "queue.json")
    with pytest.raises(TaskQueueError, match="Status inválido"):
        queue.list_tasks("running")
