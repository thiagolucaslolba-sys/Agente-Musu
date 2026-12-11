"""Offline tests for the official queue's recent-completed dashboard summary."""

import json

from muso import central


def _setup_rendering(tmp_path, monkeypatch, queue_text):
    central_dir = tmp_path / "CENTRAL"
    central_dir.mkdir()
    (central_dir / "QUEUE.md").write_text(queue_text, encoding="utf-8")
    (central_dir / "MEMORY.md").write_text("Sem registros de memória.\n", encoding="utf-8")
    monkeypatch.setattr(central, "central_health", lambda root: {
        "ok": True, "status": "healthy", "reasons": [], "warnings": [],
        "queue": {"blocked": 0}, "budget": {},
    })
    monkeypatch.setattr(central, "_local_queue_json", lambda root: None)
    monkeypatch.setattr(central, "_budget_json", lambda root: {
        "date_utc": "2026-12-11", "has_records": False,
        "totals": {"calls": 0, "failed_calls": 0, "estimated_input_tokens": 0,
                   "reported_input_tokens": 0, "reserved_output_tokens": 0,
                   "reported_output_tokens": 0, "effective_input_tokens": 0,
                   "effective_output_tokens": 0},
        "limits": {"calls_per_day": 10, "input_tokens_per_day": 100,
                   "output_tokens_per_day": 100, "output_tokens_per_call": 10},
    })
    monkeypatch.setattr(central, "_collaboration_json", lambda root: None)
    monkeypatch.setattr(central, "_render_budget", lambda root: [])
    monkeypatch.setattr(central, "_render_latest_collaboration", lambda root: [])
    monkeypatch.delenv("MUSO_QUEUE_FILE", raising=False)
    monkeypatch.delenv("MUSO_USAGE_FILE", raising=False)
    monkeypatch.delenv("MUSO_COLLAB_REPORT_DIR", raising=False)


def _task(number, status="x", title=None, suffix=""):
    title = title or f"Tarefa {number}"
    return f"- [{status}] [TASK-20261211-{number:03d}] {title}{suffix}\n"


def test_recent_completed_more_than_five_keeps_latest_five_in_official_queue_order(
    tmp_path, monkeypatch
):
    queue_text = "".join(
        _task(number, suffix=" — anotação interna que não deve aparecer")
        for number in range(1, 8)
    )
    _setup_rendering(tmp_path, monkeypatch, queue_text)

    recent = central._recent_completed(queue_text)
    assert [entry["id"] for entry in recent] == [
        f"TASK-20261211-{number:03d}" for number in range(3, 8)
    ]
    assert len(recent) == 5
    assert all("anotação interna" not in entry["title"] for entry in recent)

    text_output = central.render_central_dashboard(tmp_path)
    json_output = json.loads(central.render_central_json(tmp_path))
    html_output = central.render_central_html(tmp_path)
    assert "Últimas tarefas concluídas (fila oficial)" in text_output
    assert [entry["id"] for entry in json_output["recent_completed"]] == [
        f"TASK-20261211-{number:03d}" for number in range(3, 8)
    ]
    assert '<h2 id="recent-completed-heading">Últimas tarefas concluídas (fila oficial)</h2>' in html_output
    assert "anotação interna" not in text_output
    assert "anotação interna" not in html_output


def test_recent_completed_with_fewer_than_five_returns_all_in_queue_order(
    tmp_path, monkeypatch
):
    queue_text = _task(1) + _task(2) + _task(3, status="~")
    _setup_rendering(tmp_path, monkeypatch, queue_text)

    recent = central._recent_completed(queue_text)
    assert [entry["id"] for entry in recent] == [
        "TASK-20261211-001", "TASK-20261211-002"
    ]
    payload = json.loads(central.render_central_json(tmp_path))
    assert payload["recent_completed"] == recent


def test_recent_completed_with_no_completed_tasks_is_empty_in_all_formats(
    tmp_path, monkeypatch
):
    queue_text = _task(1, status=" ") + _task(2, status="!")
    _setup_rendering(tmp_path, monkeypatch, queue_text)

    assert central._recent_completed(queue_text) == []
    text_output = central.render_central_dashboard(tmp_path)
    payload = json.loads(central.render_central_json(tmp_path))
    html_output = central.render_central_html(tmp_path)
    assert payload["recent_completed"] == []
    assert "Nenhuma tarefa concluída." in text_output
    assert "Nenhuma tarefa concluída." in html_output


def test_recent_completed_html_title_is_escaped(tmp_path, monkeypatch):
    queue_text = _task(1, title="<script>alert(1)</script> & tarefa")
    _setup_rendering(tmp_path, monkeypatch, queue_text)

    output = central.render_central_html(tmp_path)
    assert "&lt;script&gt;alert(1)&lt;/script&gt; &amp; tarefa" in output
    assert "<script>" not in output
