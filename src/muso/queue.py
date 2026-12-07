"""Persistent, dependency-free task queue for Agente Muso."""

from __future__ import annotations

import json
import os
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

VALID_STATUSES = {"pending", "in_progress", "done", "blocked"}


class TaskQueueError(ValueError):
    """Raised when queue data or a requested state transition is invalid."""


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class TaskQueue:
    """A JSON-backed queue that permits only one active task at a time.

    The queue uses only the Python standard library. It does not execute task
    contents, call a model, access the network, or run shell commands.
    """

    def __init__(self, storage_path: str | Path) -> None:
        self.storage_path = Path(storage_path).expanduser().resolve()

    def list_tasks(self, status: str | None = None) -> list[dict[str, Any]]:
        tasks = self._read()
        if status is not None:
            if status not in VALID_STATUSES:
                raise TaskQueueError(f"Status inválido: {status}")
            tasks = [task for task in tasks if task["status"] == status]
        return [dict(task) for task in tasks]

    def add_task(
        self,
        title: str,
        description: str = "",
        acceptance_criteria: str = "",
    ) -> dict[str, Any]:
        clean_title = title.strip()
        if not clean_title:
            raise TaskQueueError("O título da tarefa não pode ficar vazio.")

        now = _utc_now()
        task = {
            "id": uuid.uuid4().hex[:10],
            "title": clean_title,
            "description": description.strip(),
            "acceptance_criteria": acceptance_criteria.strip(),
            "status": "pending",
            "created_at": now,
            "updated_at": now,
            "block_reason": "",
        }
        tasks = self._read()
        tasks.append(task)
        self._write(tasks)
        return dict(task)

    def start_next(self) -> dict[str, Any] | None:
        """Return the current task or start the oldest pending task."""
        tasks = self._read()
        for task in tasks:
            if task["status"] == "in_progress":
                return dict(task)

        for task in tasks:
            if task["status"] == "pending":
                task["status"] = "in_progress"
                task["updated_at"] = _utc_now()
                self._write(tasks)
                return dict(task)
        return None

    def complete_task(self, task_id: str) -> dict[str, Any]:
        return self._change_status(task_id, "done")

    def block_task(self, task_id: str, reason: str) -> dict[str, Any]:
        clean_reason = reason.strip()
        if not clean_reason:
            raise TaskQueueError("Informe o motivo do bloqueio.")
        return self._change_status(task_id, "blocked", clean_reason)

    def _change_status(
        self, task_id: str, new_status: str, reason: str = ""
    ) -> dict[str, Any]:
        tasks = self._read()
        for task in tasks:
            if task["id"] != task_id:
                continue
            if new_status == "done" and task["status"] != "in_progress":
                raise TaskQueueError(
                    "Só é possível concluir uma tarefa que esteja em andamento."
                )
            if new_status == "blocked" and task["status"] not in {
                "pending",
                "in_progress",
            }:
                raise TaskQueueError("A tarefa não pode ser bloqueada neste estado.")
            task["status"] = new_status
            task["updated_at"] = _utc_now()
            task["block_reason"] = reason
            self._write(tasks)
            return dict(task)
        raise TaskQueueError(f"Tarefa não encontrada: {task_id}")

    def _read(self) -> list[dict[str, Any]]:
        if not self.storage_path.exists():
            return []
        try:
            data = json.loads(self.storage_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise TaskQueueError("O arquivo da fila contém JSON inválido.") from exc
        except OSError as exc:
            raise TaskQueueError(f"Não foi possível ler a fila: {exc}") from exc

        if not isinstance(data, list):
            raise TaskQueueError("O arquivo da fila deve conter uma lista JSON.")
        for index, task in enumerate(data):
            if not isinstance(task, dict):
                raise TaskQueueError(f"Registro inválido na posição {index}.")
            required = {"id", "title", "status", "created_at", "updated_at"}
            if not required.issubset(task):
                raise TaskQueueError(f"Campos obrigatórios ausentes na posição {index}.")
            if task["status"] not in VALID_STATUSES:
                raise TaskQueueError(f"Status inválido na posição {index}.")
        return data

    def _write(self, tasks: list[dict[str, Any]]) -> None:
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path: str | None = None
        try:
            with tempfile.NamedTemporaryFile(
                "w",
                encoding="utf-8",
                dir=self.storage_path.parent,
                prefix=f".{self.storage_path.name}.",
                suffix=".tmp",
                delete=False,
            ) as temporary_file:
                temporary_path = temporary_file.name
                json.dump(tasks, temporary_file, ensure_ascii=False, indent=2)
                temporary_file.write("\n")
                temporary_file.flush()
                os.fsync(temporary_file.fileno())
            os.replace(temporary_path, self.storage_path)
        except OSError as exc:
            if temporary_path:
                try:
                    os.unlink(temporary_path)
                except OSError:
                    pass
            raise TaskQueueError(f"Não foi possível salvar a fila: {exc}") from exc
