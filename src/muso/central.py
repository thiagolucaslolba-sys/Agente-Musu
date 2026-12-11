"""Read-only local dashboard for the official queue, memory, budget and collaboration."""

from __future__ import annotations

import json
import os
import re
from collections import Counter
from datetime import datetime
from pathlib import Path

from .budget import UsageBudget, UsageBudgetError
from .queue import TaskQueue, TaskQueueError
from .collaboration_report import (
    CollaborationReportError,
    load_collaboration_report,
)

_STATUS_RE = re.compile(r"^\s*-\s*\[([ ~x!])\]\s*(.*?)\s*$", re.IGNORECASE)
_MEMORY_HEADING_RE = re.compile(r"^##\s+(M-\d{8}-\d{3}\b.*)$")
_FIELD_RE = re.compile(r"^-\s*(Status|Próximo passo|Bloqueios):\s*(.*)$", re.IGNORECASE)
_REPORT_ID_RE = re.compile(r"collab-\d{8}T\d{6}Z-[0-9a-f]{12}\.json\Z")


class CentralReadError(Exception):
    """Raised when an official local central file cannot be read safely."""


def _read_required(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise CentralReadError(f"arquivo obrigatório ausente: {path}") from exc
    except (OSError, UnicodeError) as exc:
        raise CentralReadError(f"não foi possível ler {path}: {exc}") from exc


def _parse_queue(content: str) -> tuple[Counter, list[str], list[tuple[str, str]]]:
    counts: Counter = Counter({key: 0 for key in (" ", "~", "x", "!")})
    pending: list[str] = []
    blocked: list[tuple[str, str]] = []

    for line in content.splitlines():
        match = _STATUS_RE.match(line)
        if not match:
            continue
        marker, description = match.groups()
        marker = marker.lower()
        counts[marker] += 1
        description = description.strip()
        if marker == " ":
            pending.append(description or "(tarefa sem título)")
        elif marker == "!":
            reason = "motivo não informado"
            for separator in (" — ", " – ", ": ", " porque "):
                if separator in description:
                    candidate = description.split(separator, 1)[1].strip()
                    if candidate:
                        reason = candidate
                    break
            blocked.append((description or "(tarefa sem título)", reason))

    return counts, pending, blocked


def _latest_memory_record(content: str) -> str:
    lines = content.splitlines()
    headings = [
        index
        for index, line in enumerate(lines)
        if _MEMORY_HEADING_RE.match(line.strip())
    ]
    if not headings:
        return "Nenhum registro M-AAAAMMDD-NNN encontrado."

    start = headings[-1]
    end = next(
        (index for index in range(start + 1, len(lines)) if lines[index].startswith("## ")),
        len(lines),
    )
    heading_match = _MEMORY_HEADING_RE.match(lines[start].strip())
    fields: dict[str, str] = {}
    for line in lines[start + 1 : end]:
        match = _FIELD_RE.match(line.strip())
        if match:
            fields[match.group(1).lower()] = match.group(2).strip()

    parts = [heading_match.group(1)]
    for key in ("status", "bloqueios", "próximo passo"):
        value = fields.get(key)
        if value:
            parts.append(f"{key.capitalize()}: {value}")
    return "\n".join(parts)


def _render_budget(root: Path) -> list[str]:
    configured_path = os.getenv("MUSO_USAGE_FILE", str(root / "data" / "usage.json"))
    try:
        snapshot = UsageBudget.from_environment(storage_path=configured_path).snapshot()
    except UsageBudgetError as exc:
        raise CentralReadError(f"não foi possível consultar o orçamento local: {exc}") from exc

    totals = snapshot["totals"]
    limits = snapshot["limits"]
    lines = [
        "",
        f"Orçamento local do dia (UTC {snapshot['date_utc']}):",
        f"Limites: chamadas {limits['calls_per_day']}; entrada {limits['input_tokens_per_day']} tokens; saída {limits['output_tokens_per_day']} tokens; saída por chamada {limits['output_tokens_per_call']} tokens.",
    ]
    recorded = any(
        totals[key] > 0
        for key in (
            "calls",
            "estimated_input_tokens",
            "reserved_output_tokens",
            "reported_input_tokens",
            "reported_output_tokens",
            "failed_calls",
        )
    )
    if not recorded:
        lines.append("- Nenhum registro.")
        return lines

    lines.extend(
        [
            f"- Chamadas: {totals['calls']}/{limits['calls_per_day']} (falhas: {totals['failed_calls']}).",
            f"- Entrada reservada/estimada: {totals['estimated_input_tokens']}/{limits['input_tokens_per_day']} tokens (reportada: {totals['reported_input_tokens']}).",
            f"- Saída reservada: {totals['reserved_output_tokens']}/{limits['output_tokens_per_day']} tokens (reportada: {totals['reported_output_tokens']}).",
        ]
    )
    return lines


def _render_latest_collaboration(root: Path) -> list[str]:
    configured_dir = os.getenv(
        "MUSO_COLLAB_REPORT_DIR",
        str(root / "data" / "collaboration_reports"),
    )
    directory = Path(configured_dir).expanduser()
    lines = ["", "Último relatório de colaboração persistido:"]
    if not directory.exists():
        lines.append("- Nenhum registro.")
        return lines
    if not directory.is_dir():
        raise CentralReadError(f"diretório de relatórios inválido: {directory}")

    try:
        candidates = [
            path for path in directory.iterdir()
            if _REPORT_ID_RE.fullmatch(path.name)
        ]
    except OSError as exc:
        raise CentralReadError(f"não foi possível listar relatórios em {directory}") from exc

    if not candidates:
        lines.append("- Nenhum registro.")
        return lines

    reports = []
    try:
        for path in candidates:
            report = load_collaboration_report(path.stem, directory=directory)
            created = datetime.fromisoformat(report["created_at"].replace("Z", "+00:00"))
            reports.append((created, report))
    except CollaborationReportError as exc:
        raise CentralReadError(f"relatório local inválido: {exc}") from exc

    _, report = max(reports, key=lambda item: item[0])
    primary = report["primary"]
    reviewer = report["reviewer"]

    def step(label: str, data: dict[str, object]) -> str:
        estimated = data["estimated_input_tokens"]
        reported_in = data["reported_input_tokens"]
        reserved = data["reserved_output_tokens"]
        reported_out = data["reported_output_tokens"]
        return (
            f"- {label}: {data['provider']} | entrada estimada={estimated if estimated is not None else 'n/d'}, "
            f"entrada reportada={reported_in if reported_in is not None else 'n/d'}, "
            f"saída reservada={reserved if reserved is not None else 'n/d'}, "
            f"saída reportada={reported_out if reported_out is not None else 'n/d'} tokens."
        )

    lines.extend(
        [
            f"- ID: {report['id']}",
            f"- Data (UTC): {report['created_at']}",
            f"- Provedores: {primary['provider']} → {reviewer['provider']}",
            step("Etapa primária", primary),
            step("Etapa revisora", reviewer),
        ]
    )
    return lines


def render_central_dashboard(root: str | Path = ".") -> str:
    """Render a deterministic local summary without network access or writes."""
    repository_root = Path(root)
    queue_path = repository_root / "CENTRAL" / "QUEUE.md"
    memory_path = repository_root / "CENTRAL" / "MEMORY.md"
    queue_text = _read_required(queue_path)
    memory_text = _read_required(memory_path)

    counts, pending, blocked = _parse_queue(queue_text)
    lines = [
        "CENTRAL DO AGENTE MUSO — somente leitura",
        f"Fila: [ ] {counts[' ']} | [~] {counts['~']} | [x] {counts['x']} | [!] {counts['!']}",
        "",
        "Próxima tarefa pendente desbloqueada:",
        f"- {pending[0]}" if pending else "- Nenhuma identificada.",
        "",
        "Tarefas bloqueadas:",
    ]
    if blocked:
        lines.extend(f"- {title} | Motivo: {reason}" for title, reason in blocked)
    else:
        lines.append("- Nenhuma.")
    local_queue = _local_queue_json(repository_root)
    lines.extend(["", "Fila local do CLI (JSON auxiliar; separada da fila oficial):"])
    if local_queue is None:
        lines.append("- Arquivo ausente; nenhuma fila local configurada.")
    else:
        local_counts = local_queue["counts"]
        lines.append(
            "- Contagens: "
            f"pendentes {local_counts['pending']} | em andamento {local_counts['in_progress']} | "
            f"concluídas {local_counts['completed']} | bloqueadas {local_counts['blocked']}."
        )
        next_local = local_queue["next"]
        if next_local is None:
            lines.append("- Próxima tarefa pendente: nenhuma.")
        else:
            lines.append(
                f"- Próxima tarefa pendente: {next_local['id']} — {next_local['title']}"
            )
    lines.extend(["", "Último registro de memória:", _latest_memory_record(memory_text)])
    lines.extend(_render_budget(repository_root))
    lines.extend(_render_latest_collaboration(repository_root))
    return "\n".join(lines)

def _memory_json(content: str) -> dict[str, str | None]:
    """Return the latest memory heading and the same three safe summary fields."""
    rendered = _latest_memory_record(content)
    if rendered.startswith("Nenhum registro"):
        return {"heading": None, "status": None, "blocked": None, "next_step": None}

    lines = rendered.splitlines()
    fields: dict[str, str | None] = {
        "heading": lines[0],
        "status": None,
        "blocked": None,
        "next_step": None,
    }
    prefixes = {
        "Status: ": "status",
        "Bloqueios: ": "blocked",
        "Próximo passo: ": "next_step",
    }
    for line in lines[1:]:
        for prefix, key in prefixes.items():
            if line.startswith(prefix):
                fields[key] = line[len(prefix):]
                break
    return fields


def _budget_json(root: Path) -> dict[str, object]:
    configured_path = os.getenv("MUSO_USAGE_FILE", str(root / "data" / "usage.json"))
    try:
        snapshot = UsageBudget.from_environment(storage_path=configured_path).snapshot()
    except UsageBudgetError as exc:
        raise CentralReadError(f"não foi possível consultar o orçamento local: {exc}") from exc

    totals = snapshot["totals"]
    recorded = any(
        totals[key] > 0
        for key in (
            "calls",
            "estimated_input_tokens",
            "reserved_output_tokens",
            "reported_input_tokens",
            "reported_output_tokens",
            "failed_calls",
        )
    )
    return {
        "date_utc": snapshot["date_utc"],
        "has_records": recorded,
        "totals": {
            key: totals[key]
            for key in (
                "calls",
                "failed_calls",
                "estimated_input_tokens",
                "reported_input_tokens",
                "reserved_output_tokens",
                "reported_output_tokens",
                "effective_input_tokens",
                "effective_output_tokens",
            )
        },
        "limits": dict(snapshot["limits"]),
    }


def _collaboration_json(root: Path) -> dict[str, object] | None:
    configured_dir = os.getenv(
        "MUSO_COLLAB_REPORT_DIR",
        str(root / "data" / "collaboration_reports"),
    )
    directory = Path(configured_dir).expanduser()
    if not directory.exists():
        return None
    if not directory.is_dir():
        raise CentralReadError(f"diretório de relatórios inválido: {directory}")

    try:
        candidates = [
            path for path in directory.iterdir()
            if _REPORT_ID_RE.fullmatch(path.name)
        ]
    except OSError as exc:
        raise CentralReadError(f"não foi possível listar relatórios em {directory}") from exc
    if not candidates:
        return None

    reports = []
    try:
        for path in candidates:
            report = load_collaboration_report(path.stem, directory=directory)
            created = datetime.fromisoformat(report["created_at"].replace("Z", "+00:00"))
            reports.append((created, report))
    except CollaborationReportError as exc:
        raise CentralReadError(f"relatório local inválido: {exc}") from exc

    _, report = max(reports, key=lambda item: item[0])

    def safe_step(data: dict[str, object]) -> dict[str, object]:
        return {
            "provider": data["provider"],
            "estimated_input_tokens": data["estimated_input_tokens"],
            "reported_input_tokens": data["reported_input_tokens"],
            "reserved_output_tokens": data["reserved_output_tokens"],
            "reported_output_tokens": data["reported_output_tokens"],
        }

    return {
        "id": report["id"],
        "created_at": report["created_at"],
        "providers": {
            "primary": report["primary"]["provider"],
            "reviewer": report["reviewer"]["provider"],
        },
        "steps": {
            "primary": safe_step(report["primary"]),
            "reviewer": safe_step(report["reviewer"]),
        },
    }


def _local_queue_json(root: Path) -> dict[str, object] | None:
    """Expose safe metadata from the CLI queue without replacing the official Markdown queue."""
    configured_path = os.getenv("MUSO_QUEUE_FILE", str(root / "data" / "queue.json"))
    path = Path(configured_path).expanduser()
    if not path.exists():
        return None
    try:
        tasks = TaskQueue(path).list_tasks()
    except TaskQueueError as exc:
        raise CentralReadError(f"não foi possível consultar a fila local do CLI: {exc}") from exc

    counts = Counter({status: 0 for status in ("pending", "in_progress", "done", "blocked")})
    pending = []
    blocked = []
    for task in tasks:
        status = task["status"]
        counts[status] += 1
        if status == "pending" and not pending:
            pending.append({"id": task["id"], "title": task["title"]})
        elif status == "blocked":
            blocked.append({
                "id": task["id"],
                "title": task["title"],
                "reason": task.get("block_reason", ""),
            })

    return {
        "counts": {
            "pending": counts["pending"],
            "in_progress": counts["in_progress"],
            "completed": counts["done"],
            "blocked": counts["blocked"],
        },
        "next": pending[0] if pending else None,
        "blocked": blocked,
    }


def render_central_json(root: str | Path = ".") -> str:
    """Render the stable, read-only central summary as JSON without content fields."""
    repository_root = Path(root)
    queue_path = repository_root / "CENTRAL" / "QUEUE.md"
    memory_path = repository_root / "CENTRAL" / "MEMORY.md"
    queue_text = _read_required(queue_path)
    memory_text = _read_required(memory_path)

    counts, pending, blocked = _parse_queue(queue_text)
    local_queue = _local_queue_json(repository_root)
    payload = {
        "schema_version": 1,
        "queue": {
            "counts": {
                "pending": counts[" "],
                "in_progress": counts["~"],
                "completed": counts["x"],
                "blocked": counts["!"],
            },
            "next": pending[0] if pending else None,
            "blocked": [
                {"task": title, "reason": reason}
                for title, reason in blocked
            ],
        },
        "local_queue": local_queue,
        "last_memory": _memory_json(memory_text),
        "budget": _budget_json(repository_root),
        "last_collaboration": _collaboration_json(repository_root),
    }
    return json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True)

