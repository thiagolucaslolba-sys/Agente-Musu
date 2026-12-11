"""Read-only task reports built from the local operational records."""

from __future__ import annotations

import json
import os
import re
import unicodedata
from pathlib import Path
from typing import Any

_MEMORY_HEADER = re.compile(r"(?m)^## (M-\d{8}-\d{3}) — (.+)$")
_MEMORY_FIELDS = {
    "Data (UTC)": "Data (UTC)",
    "Ciclo/Tarefa": "Ciclo/Tarefa",
    "Objetivo": "Objetivo",
    "Decisão": "Decisão",
    "Status": "Status",
    "Evidências": "Evidências",
    "Bloqueios": "Bloqueios",
    "Próximo passo": "Próximo passo",
}
_FIELD_LINE = re.compile(r"^- (Data \(UTC\)|Ciclo/Tarefa|Objetivo|Decisão|Status|Evidências|Bloqueios|Próximo passo):\s*(.*)$")
_SECRET_ASSIGNMENT = re.compile(
    r"(?i)\b(GROQ_API_KEY|GEMINI_API_KEY|GOOGLE_API_KEY|API_KEY|ACCESS_TOKEN|SECRET)"
    r"\s*[:=]\s*[^\s,;]+"
)
_BEARER = re.compile(r"(?i)\bBearer\s+\S+")
_SECRET_PREFIX = re.compile(r"\b(?:sk|gsk|AIza)[-_][A-Za-z0-9_-]{8,}\b")
_QUEUE_ID = re.compile(r"[0-9a-f]{10}")
_QUEUE_STATUSES = {
    "pending": "pendente",
    "in_progress": "em andamento",
    "done": "concluída",
    "blocked": "bloqueada",
}


class TaskReportError(ValueError):
    """Raised when a task report cannot be built unambiguously."""


def _default_project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _safe_value(value: str, *, limit: int = 600) -> str:
    """Bound field output and redact common credential formats."""
    clean = "".join(
        character for character in value.strip()
        if unicodedata.category(character) not in {"Cc", "Cf", "Cs"}
    )
    clean = _SECRET_ASSIGNMENT.sub(r"\1=[redigido]", clean)
    clean = _BEARER.sub("Bearer [redigido]", clean)
    clean = _SECRET_PREFIX.sub("[segredo redigido]", clean)
    if len(clean) > limit:
        clean = clean[: limit - 1].rstrip() + "…"
    return clean or "não registrado"


def _read_memory_records(memory_path: Path) -> tuple[list[dict[str, Any]], list[str]]:
    if not memory_path.exists():
        raise TaskReportError(f"Arquivo de memória não encontrado: {memory_path.name}.")
    try:
        content = memory_path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise TaskReportError("Não foi possível ler CENTRAL/MEMORY.md.") from exc

    matches = list(_MEMORY_HEADER.finditer(content))
    records: list[dict[str, Any]] = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(content)
        section = content[match.end():end]
        fields: dict[str, str] = {}
        for line in section.splitlines():
            stripped = line.strip()
            if not stripped:
                continue
            field_match = _FIELD_LINE.match(stripped)
            if not field_match:
                raise TaskReportError(
                    f"Conteúdo extra ou campo multilinha em {match.group(1)}; "
                    "cada campo da memória deve ocupar uma única linha."
                )
            field, value = field_match.groups()
            if field in fields:
                raise TaskReportError(
                    f"Campo duplicado em {match.group(1)}: {field}."
                )
            fields[field] = value
        missing_fields = sorted(set(_MEMORY_FIELDS).difference(fields))
        if missing_fields:
            missing = ", ".join(missing_fields)
            raise TaskReportError(f"Campos ausentes em {match.group(1)}: {missing}.")
        records.append(
            {
                "id": match.group(1),
                "title": match.group(2).strip(),
                "fields": fields,
            }
        )

    known_ids = [record["id"] for record in records]
    seen_ids: set[str] = set()
    for record_id in known_ids:
        if record_id in seen_ids:
            raise TaskReportError(f"ID duplicado na memória: {record_id}.")
        seen_ids.add(record_id)
    return records, known_ids


def _queue_file_path(project_root: Path) -> Path:
    configured = os.getenv("MUSO_QUEUE_FILE")
    if configured:
        return Path(configured).expanduser().resolve()
    return project_root / "data" / "queue.json"


def _read_queue_tasks(queue_path: Path) -> list[dict[str, Any]]:
    if not queue_path.exists():
        return []
    try:
        raw = json.loads(queue_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise TaskReportError("Arquivo local da fila ausente ou com JSON inválido.") from exc

    if not isinstance(raw, list):
        raise TaskReportError("O arquivo local da fila deve conter uma lista JSON.")

    required = {"id", "title", "status", "created_at", "updated_at"}
    tasks: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for index, task in enumerate(raw):
        if not isinstance(task, dict) or not required.issubset(task):
            raise TaskReportError(f"Registro inválido na posição {index} da fila local.")
        task_id = task["id"]
        title = task["title"]
        status = task["status"]
        if (
            not isinstance(task_id, str)
            or not _QUEUE_ID.fullmatch(task_id)
            or not isinstance(title, str)
            or not isinstance(status, str)
            or status not in _QUEUE_STATUSES
            or not isinstance(task["created_at"], str)
            or not isinstance(task["updated_at"], str)
        ):
            raise TaskReportError(f"Campos inválidos na posição {index} da fila local.")
        if task_id in seen_ids:
            raise TaskReportError(f"ID duplicado na fila local: {task_id}.")
        seen_ids.add(task_id)
        tasks.append(task)
    return tasks


def _render_memory_report(record: dict[str, Any], *, summary: bool) -> str:
    fields = record["fields"]
    lines = [
        "RELATÓRIO DE TAREFA",
        f"Tarefa: {_safe_value(record['title'], limit=180)}",
        f"ID: {record['id']}",
        f"Data (UTC): {_safe_value(fields.get('Data (UTC)', ''))}",
        f"Ciclo/Tarefa: {_safe_value(fields.get('Ciclo/Tarefa', ''))}",
        f"Status: {_safe_value(fields.get('Status', ''))}",
        f"Bloqueios: {_safe_value(fields.get('Bloqueios', ''))}",
        f"Próximo passo: {_safe_value(fields.get('Próximo passo', ''))}",
    ]
    if not summary:
        lines.extend(
            [
                f"Objetivo: {_safe_value(fields.get('Objetivo', ''))}",
                f"Decisão: {_safe_value(fields.get('Decisão', ''))}",
                f"Evidências: {_safe_value(fields.get('Evidências', ''))}",
                "Fonte: CENTRAL/MEMORY.md",
                (
                    "Nota: CENTRAL/LOG.md e CENTRAL/DECISIONS.md não são reproduzidos "
                    "no relatório; consulte esses arquivos manualmente para contexto narrativo."
                ),
            ]
        )
    return "\n".join(lines)


def _render_queue_report(task: dict[str, Any], *, summary: bool) -> str:
    status = _QUEUE_STATUSES[task["status"]]
    blocked = (
        "há bloqueio registrado; o motivo não é reproduzido"
        if task["status"] == "blocked"
        else "nenhum bloqueio indicado pelo status atual"
    )
    lines = [
        "RELATÓRIO DE TAREFA",
        f"Tarefa: {_safe_value(task['title'], limit=180)}",
        f"ID da fila: {task['id']}",
        f"Status: {status}",
        f"Criada em: {_safe_value(task['created_at'], limit=80)}",
        f"Atualizada em: {_safe_value(task['updated_at'], limit=80)}",
        f"Bloqueios: {blocked}",
    ]
    if not summary:
        lines.extend(
            [
                "Evidências: a fila JSON registra estado e datas, não evidências de CI.",
                "Fonte: arquivo local de fila (data/queue.json ou MUSO_QUEUE_FILE).",
                (
                    "Nota: descrição e critérios da tarefa são omitidos; "
                    "o relatório não reproduz conteúdo de trabalho."
                ),
            ]
        )
    return "\n".join(lines)


def render_task_report(
    task_id: str,
    *,
    summary: bool = False,
    project_root: str | Path | None = None,
    queue_path: str | Path | None = None,
) -> str:
    """Return a mobile-friendly report without writing files or calling providers.

    M-YYYYMMDD-NNN IDs are reserved for CENTRAL/MEMORY.md. Queue task IDs use
    exactly ten lowercase hexadecimal characters, as produced by TaskQueue.
    Both source files are validated in full before resolving an ID: an unrelated
    malformed or duplicate record aborts the report (fail-closed behavior).
    Memory fields must each occupy one line. LOG.md and DECISIONS.md are never
    read or reproduced; their narrative content remains a manual reference.
    """
    clean_id = task_id.strip() if isinstance(task_id, str) else ""
    is_memory_id = bool(re.fullmatch(r"M-\d{8}-\d{3}", clean_id))
    is_queue_id = bool(re.fullmatch(r"[0-9a-f]{10}", clean_id))
    if not (is_memory_id or is_queue_id):
        raise TaskReportError(
            "ID inválido. Use M-AAAAMMDD-NNN (memória) ou 10 caracteres hexadecimais (fila)."
        )

    root = Path(project_root).expanduser().resolve() if project_root else _default_project_root()
    if is_memory_id:
        records, known_ids = _read_memory_records(root / "CENTRAL" / "MEMORY.md")
        matches = [record for record in records if record["id"] == clean_id]
        if len(matches) > 1:
            raise TaskReportError(
                f"ID duplicado na memória: {clean_id} ({len(matches)} registros)."
            )
        if not matches:
            known = ", ".join(known_ids) if known_ids else "nenhum"
            raise TaskReportError(
                f"Sem registro para {clean_id}. IDs de memória conhecidos: {known}."
            )
        return _render_memory_report(matches[0], summary=summary)

    selected_queue_path = (
        Path(queue_path).expanduser().resolve()
        if queue_path is not None
        else _queue_file_path(root)
    )
    tasks = _read_queue_tasks(selected_queue_path)
    matches = [task for task in tasks if task["id"] == clean_id]
    if len(matches) > 1:
        raise TaskReportError(
            f"ID duplicado na fila local: {clean_id} ({len(matches)} registros)."
        )
    if not matches:
        records, known_memory_ids = _read_memory_records(root / "CENTRAL" / "MEMORY.md")
        known_queue_ids = [task["id"] for task in tasks]
        known = known_queue_ids + known_memory_ids
        preview = ", ".join(known[:12]) if known else "nenhum"
        suffix = " (lista limitada a 12 IDs)" if len(known) > 12 else ""
        raise TaskReportError(f"Sem registro para {clean_id}. IDs conhecidos: {preview}{suffix}.")
    return _render_queue_report(matches[0], summary=summary)
