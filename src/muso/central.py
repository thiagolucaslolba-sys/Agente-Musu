"""Read-only local dashboard for the official queue, memory, budget and collaboration."""

from __future__ import annotations

import html
import json
import os
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from .budget import UsageBudget, UsageBudgetError
from .queue import TaskQueue, TaskQueueError
from ._version import __version__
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


def _recent_completed(content: str, limit: int = 5) -> list[dict[str, str | None]]:
    """Return only safe task identifiers/titles for completed official-queue entries."""
    completed: list[dict[str, str | None]] = []
    for line in content.splitlines():
        match = _STATUS_RE.match(line)
        if not match or match.group(1).lower() != "x":
            continue
        description = match.group(2).strip()
        task_match = re.match(r"^\[(TASK-[A-Za-z0-9-]+)\]\s*(.*)$", description)
        if task_match:
            task_id, title = task_match.groups()
        else:
            task_id, title = None, description
        # Queue annotations after an em dash are evidence/details, not dashboard titles.
        title = title.split(" — ", 1)[0].split(" – ", 1)[0].strip()
        title = re.sub(r"https?://\S+|[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", "[redacted]", title)
        title = re.sub(r"[\x00-\x1f\x7f]", " ", title)
        title = re.sub(r"\s+", " ", title).strip()[:120]
        if title:
            completed.append({"id": task_id, "title": title})
    return completed[-limit:] if limit > 0 else []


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


def _budget_usage_percentages(
    totals: dict[str, int], limits: dict[str, int]
) -> dict[str, float | None]:
    """Return daily usage percentages; a zero limit is explicitly not applicable."""
    metrics = (
        ("calls", totals["calls"], limits["calls_per_day"]),
        ("input_tokens", totals["effective_input_tokens"], limits["input_tokens_per_day"]),
        ("output_tokens", totals["effective_output_tokens"], limits["output_tokens_per_day"]),
    )
    return {
        key: round(used * 100 / limit, 1) if limit > 0 else None
        for key, used, limit in metrics
    }


def _format_usage_percentage(value: float | None) -> str:
    return f"{value:g}%" if value is not None else "n/d (limite zero)"


def _budget_progress(label: str, value: float | None) -> str:
    """Render an accessible, clamped HTML progress bar for a budget metric."""
    display = _format_usage_percentage(value)
    if value is None:
        width = 0.0
        value_attribute = ""
        state = "unavailable"
    else:
        width = min(100.0, max(0.0, float(value)))
        value_attribute = f' aria-valuenow="{width:g}"'
        state = "unhealthy" if value >= 100 else "warning" if value >= 80 else "healthy"
    label_html = html.escape(label, quote=True)
    display_html = html.escape(display, quote=True)
    return (
        f'<div class="budget-progress"><p><strong>{label_html}:</strong> {display_html}</p>'
        '<div class="progress-track">'
        f'<div class="progress-fill progress-{state}" role="progressbar" aria-label="{label_html}" '
        f'aria-valuemin="0" aria-valuemax="100"{value_attribute} '
        f'aria-valuetext="{display_html}" style="width:{width:g}%"></div>'
        '</div></div>'
    )


def _render_budget(root: Path) -> list[str]:
    configured_path = os.getenv("MUSO_USAGE_FILE", str(root / "data" / "usage.json"))
    try:
        snapshot = UsageBudget.from_environment(storage_path=configured_path).snapshot()
    except UsageBudgetError as exc:
        raise CentralReadError(f"não foi possível consultar o orçamento local: {exc}") from exc

    totals = snapshot["totals"]
    limits = snapshot["limits"]
    usage = _budget_usage_percentages(totals, limits)
    lines = [
        "",
        f"Orçamento local do dia (UTC {snapshot['date_utc']}):",
        f"Limites: chamadas {limits['calls_per_day']}; entrada {limits['input_tokens_per_day']} tokens; saída {limits['output_tokens_per_day']} tokens; saída por chamada {limits['output_tokens_per_call']} tokens.",
        "Uso do orçamento diário: "
        f"chamadas {_format_usage_percentage(usage['calls'])}; "
        f"tokens de entrada {_format_usage_percentage(usage['input_tokens'])}; "
        f"tokens de saída {_format_usage_percentage(usage['output_tokens'])}.",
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


def _generated_at(clock: Callable[[], datetime] | None = None) -> str:
    """Return a stable UTC ISO-8601 generation timestamp using an injectable clock."""
    current = clock() if clock is not None else datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    return current.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def render_central_dashboard(
    root: str | Path = ".",
    *,
    clock: Callable[[], datetime] | None = None,
    recent_limit: int = 5,
) -> str:
    """Render a deterministic local summary without network access or writes."""
    repository_root = Path(root)
    generated_at = _generated_at(clock)
    queue_path = repository_root / "CENTRAL" / "QUEUE.md"
    memory_path = repository_root / "CENTRAL" / "MEMORY.md"
    queue_text = _read_required(queue_path)
    memory_text = _read_required(memory_path)

    counts, pending, blocked = _parse_queue(queue_text)
    recent_completed = _recent_completed(queue_text, limit=recent_limit)
    health = central_health(repository_root)
    health_lines = [
        f"Saúde da central: {health['status']}",
        "Motivos:",
    ]
    if health["reasons"]:
        health_lines.extend(f"- {reason}" for reason in health["reasons"])
    else:
        health_lines.append("- Nenhum.")
    health_lines.append("Avisos:")
    if health["warnings"]:
        health_lines.extend(f"- {warning}" for warning in health["warnings"])
    else:
        health_lines.append("- Nenhum.")
    lines = [
        "CENTRAL DO AGENTE MUSO — somente leitura",
        f"Versão do Muso: {__version__}",
        f"Gerado em (UTC): {generated_at}",
        *health_lines,
        "",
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
    lines.extend(["", "Últimas tarefas concluídas (fila oficial):"])
    if recent_completed:
        lines.extend(f"- {entry['id'] + ' — ' if entry['id'] else ''}{entry['title']}" for entry in recent_completed)
    else:
        lines.append("- Nenhuma tarefa concluída.")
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
        "usage_percent": _budget_usage_percentages(totals, snapshot["limits"]),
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



def central_health(root: str | Path = ".") -> dict[str, object]:
    """Return a read-only health verdict for the official queue and daily budget."""
    repository_root = Path(root)
    queue_text = _read_required(repository_root / "CENTRAL" / "QUEUE.md")
    counts, _, blocked = _parse_queue(queue_text)
    budget = _budget_json(repository_root)
    totals = budget["totals"]
    limits = budget["limits"]
    monitored = (
        ("calls", "chamadas", totals["calls"], limits["calls_per_day"]),
        ("input_tokens", "tokens de entrada", totals["effective_input_tokens"], limits["input_tokens_per_day"]),
        ("output_tokens", "tokens de saída", totals["effective_output_tokens"], limits["output_tokens_per_day"]),
    )
    exhausted = []
    warnings = []
    metrics = {}
    for key, label, used, limit in monitored:
        metrics[key] = {"used": used, "limit": limit}
        if used >= limit:
            exhausted.append(f"orçamento diário de {label} no limite ({used}/{limit}, >=100%)")
        elif used * 100 >= limit * 80:
            warnings.append(f"orçamento diário de {label} em atenção ({used}/{limit}, >=80%)")
    reasons = []
    if blocked:
        reasons.append(f"{len(blocked)} tarefa(s) bloqueada(s) na fila oficial")
    reasons.extend(exhausted)
    status = "unhealthy" if reasons else "warning" if warnings else "healthy"
    return {
        "ok": not reasons,
        "status": status,
        "reasons": reasons,
        "warnings": warnings,
        "queue": {"blocked": counts["!"]},
        "budget": metrics,
    }



def render_central_json(
    root: str | Path = ".",
    *,
    clock: Callable[[], datetime] | None = None,
    recent_limit: int = 5,
) -> str:
    """Render the stable, read-only central summary as JSON without content fields."""
    repository_root = Path(root)
    generated_at = _generated_at(clock)
    queue_path = repository_root / "CENTRAL" / "QUEUE.md"
    memory_path = repository_root / "CENTRAL" / "MEMORY.md"
    queue_text = _read_required(queue_path)
    memory_text = _read_required(memory_path)

    counts, pending, blocked = _parse_queue(queue_text)
    recent_completed = _recent_completed(queue_text, limit=recent_limit)
    local_queue = _local_queue_json(repository_root)
    payload = {
        "schema_version": 1,
        "version": __version__,
        "generated_at": generated_at,
        "recent_completed": recent_completed,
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
    payload["health"] = central_health(repository_root)
    return json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True)




def render_central_html(
    root: str | Path = ".",
    *,
    clock: Callable[[], datetime] | None = None,
    recent_limit: int = 5,
) -> str:
    """Render the same safe local summary as a self-contained, read-only HTML page."""
    payload = json.loads(render_central_json(root, clock=clock, recent_limit=recent_limit))
    health = central_health(root)

    def esc(value: object) -> str:
        return html.escape(str(value), quote=True)

    def item(label: str, value: object) -> str:
        return f"<li><strong>{esc(label)}:</strong> {esc(value)}</li>"

    def task_item(label: str, value: object) -> str:
        return f"<li><strong>{esc(label)}</strong> — {esc(value)}</li>"

    def data_table(
        caption: str, first_heading: str, second_heading: str,
        rows: tuple[tuple[str, object], ...] | list[tuple[str, object]],
    ) -> str:
        body = "".join(
            f'<tr><th scope="row">{esc(label)}</th><td>{esc(value)}</td></tr>'
            for label, value in rows
        )
        return (
            f"<table><caption>{esc(caption)}</caption>"
            f"<thead><tr><th scope=\"col\">{esc(first_heading)}</th>"
            f"<th scope=\"col\">{esc(second_heading)}</th></tr></thead>"
            f"<tbody>{body}</tbody></table>"
        )

    def definition_list(rows: list[tuple[str, object]]) -> str:
        return "<dl>" + "".join(
            f"<div><dt>{esc(label)}</dt><dd>{esc(value)}</dd></div>"
            for label, value in rows
        ) + "</dl>"

    queue = payload["queue"]
    counts = queue["counts"]
    queue_rows = data_table(
        "Contagem da fila oficial", "Situação", "Quantidade",
        [(label, counts[key]) for key, label in (
            ("pending", "Pendentes"), ("in_progress", "Em andamento"),
            ("completed", "Concluídas"), ("blocked", "Bloqueadas"),
        )],
    )
    next_task = queue["next"] if queue["next"] is not None else "Nenhuma identificada."
    blocked_rows = "".join(
        task_item(entry["task"], f"Motivo: {entry['reason']}")
        for entry in queue["blocked"]
    ) or "<li>Nenhuma.</li>"

    recent_rows = "".join(
        task_item(entry["id"] or "Tarefa", entry["title"])
        for entry in payload["recent_completed"]
    ) or "<li>Nenhuma tarefa concluída.</li>"

    local = payload["local_queue"]
    if local is None:
        local_content = "<p>Arquivo ausente; nenhuma fila local configurada.</p>"
    else:
        local_counts = local["counts"]
        local_rows = data_table(
            "Contagem da fila local do CLI", "Situação", "Quantidade",
            [(label, local_counts[key]) for key, label in (
                ("pending", "Pendentes"), ("in_progress", "Em andamento"),
                ("completed", "Concluídas"), ("blocked", "Bloqueadas"),
            )],
        )
        local_next = local["next"]
        local_next_text = (
            "Nenhuma identificada."
            if local_next is None
            else f"{local_next['id']} — {local_next['title']}"
        )
        local_blocked = "".join(
            task_item(f"{entry['id']} — {entry['title']}", f"Motivo: {entry['reason']}")
            for entry in local["blocked"]
        ) or "<li>Nenhuma.</li>"
        local_content = (
            f"{local_rows}<p><strong>Próxima tarefa:</strong> "
            f"{esc(local_next_text)}</p><h3>Tarefas bloqueadas</h3><ul>{local_blocked}</ul>"
        )

    memory = payload["last_memory"]
    if memory["heading"] is None:
        memory_content = "<p>Nenhum registro M-AAAAMMDD-NNN encontrado.</p>"
    else:
        memory_content = definition_list([
            (label, memory[key])
            for key, label in (
                ("heading", "Registro"), ("status", "Status"),
                ("blocked", "Bloqueios"), ("next_step", "Próximo passo"),
            ) if memory[key] is not None
        ])

    budget = payload["budget"]
    totals = budget["totals"]
    limits = budget["limits"]
    usage = budget.get("usage_percent") or _budget_usage_percentages(totals, limits)
    budget_rows = data_table(
        "Limites e consumo do orçamento local", "Métrica", "Valor",
        [
            ("Limite diário de chamadas", limits["calls_per_day"]),
            ("Limite diário de tokens de entrada", limits["input_tokens_per_day"]),
            ("Limite diário de tokens de saída", limits["output_tokens_per_day"]),
            ("Limite de saída por chamada", limits["output_tokens_per_call"]),
            ("Chamadas (falhas)", f"{totals['calls']}/{limits['calls_per_day']} (falhas: {totals['failed_calls']})"),
            ("Entrada estimada/reservada (reportada)", f"{totals['estimated_input_tokens']}/{limits['input_tokens_per_day']} (reportada: {totals['reported_input_tokens']})"),
            ("Saída reservada (reportada)", f"{totals['reserved_output_tokens']}/{limits['output_tokens_per_day']} (reportada: {totals['reported_output_tokens']})"),
        ],
    )
    budget_progress = "".join(
        _budget_progress(label, usage[key])
        for key, label in (
            ("calls", "Uso diário de chamadas"),
            ("input_tokens", "Uso diário de tokens de entrada"),
            ("output_tokens", "Uso diário de tokens de saída"),
        )
    )
    budget_content = (
        f"<p>Data UTC: {esc(budget['date_utc'])}</p>{budget_progress}{budget_rows}"
        + ("<p>Nenhum registro.</p>" if not budget["has_records"] else "")
    )


    collaboration = payload["last_collaboration"]
    if collaboration is None:
        collaboration_content = "<p>Nenhum registro.</p>"
    else:
        providers = collaboration["providers"]
        steps = collaboration["steps"]
        collaboration_content = (
            definition_list([
                ("ID", collaboration["id"]),
                ("Data UTC", collaboration["created_at"]),
                ("Provedores", f"{providers['primary']} → {providers['reviewer']}"),
                ("Etapa primária", providers["primary"]),
                ("Entrada estimada (primária)", steps["primary"]["estimated_input_tokens"]),
                ("Entrada reportada (primária)", steps["primary"]["reported_input_tokens"]),
                ("Saída reservada (primária)", steps["primary"]["reserved_output_tokens"]),
                ("Saída reportada (primária)", steps["primary"]["reported_output_tokens"]),
                ("Etapa revisora", providers["reviewer"]),
                ("Entrada estimada (revisora)", steps["reviewer"]["estimated_input_tokens"]),
                ("Entrada reportada (revisora)", steps["reviewer"]["reported_input_tokens"]),
                ("Saída reservada (revisora)", steps["reviewer"]["reserved_output_tokens"]),
                ("Saída reportada (revisora)", steps["reviewer"]["reported_output_tokens"]),
            ])
        )

    return (
        "<!doctype html>\n<html lang=\"pt-BR\">\n<head>\n"
        "<meta charset=\"utf-8\">\n<meta name=\"language\" content=\"pt-BR\">\n<meta name=\"format-detection\" content=\"telephone=no\">\n<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'\">\n<meta name=\"robots\" content=\"noindex,nofollow\">\n<meta name=\"referrer\" content=\"no-referrer\">\n<meta name=\"generator\" content=\"Agente Muso "+ __version__ +"\">\n<meta name=\"author\" content=\"Agente Muso\">\n<meta name=\"designer\" content=\"Agente Muso\">\n<meta name=\"web_author\" content=\"Agente Muso\">\n<meta name=\"owner\" content=\"Agente Muso\">\n<meta name=\"publisher\" content=\"Agente Muso\">\n<meta name=\"contributor\" content=\"Agente Muso\">\n<meta name=\"sponsor\" content=\"Agente Muso\">\n<meta name=\"funding\" content=\"Agente Muso\">\n<meta name=\"coverage\" content=\"Brasil\">\n<meta name=\"audience\" content=\"Brasil\">\n<meta name=\"target\" content=\"Brasil\">\n<meta name=\"creator\" content=\"Agente Muso\">\n<meta name=\"keywords\" content=\"agente, muso, painel local\">\n<meta name=\"copyright\" content=\"Agente Muso\">\n<meta name=\"application-name\" content=\"Agente Muso\">\n<meta name=\"mobile-web-app-capable\" content=\"yes\">\n<meta name=\"apple-mobile-web-app-capable\" content=\"yes\">\n<meta name=\"apple-mobile-web-app-status-bar-style\" content=\"default\">\n<meta name=\"apple-mobile-web-app-title\" content=\"Agente Muso\">\n<meta name=\"apple-touch-fullscreen\" content=\"yes\">\n<meta name=\"rating\" content=\"general\">\n<meta name=\"distribution\" content=\"global\">\n<meta name=\"revisit-after\" content=\"7 days\">\n<meta name=\"msapplication-TileColor\" content=\"#111827\">\n<meta name=\"MobileOptimized\" content=\"true\">\n<meta name=\"msapplication-navbutton-color\" content=\"#111827\">\n<meta name=\"description\" content=\"Painel local do Agente Muso: fila oficial, saúde, memória e orçamento em modo somente leitura.\">\n<meta name=\"color-scheme\" content=\"light dark\">\n<meta name=\"theme-color\" media=\"(prefers-color-scheme: light)\" content=\"#f6f7f9\">\n<meta name=\"theme-color\" media=\"(prefers-color-scheme: dark)\" content=\"#111827\">\n<meta name=\"viewport\" content=\"width=device-width, initial-scale=1, viewport-fit=cover\">\n"
        '<meta name="HandheldFriendly" content="true">\n'
        "<title>Central do Agente Muso</title>\n"
        "<style>:root{color-scheme:light dark;--page-bg:#f6f7f9;--text:#20242a;--muted:#4b5563;"
        "--surface:#fff;--surface-border:#778391;--track:#e5e9ef;--healthy-bg:#f0fff4;--healthy-border:#2f855a;"
        "--warning-bg:#fffaf0;--warning-border:#b7791f;--unhealthy-bg:#fff5f5;--unhealthy-border:#c53030;"
        "--healthy-fill:#2f855a;--warning-fill:#b7791f;--unhealthy-fill:#c53030;--unavailable-fill:#718096}"
        "*,*::before,*::after{box-sizing:border-box}html{max-inline-size:100%;overflow-x:clip}"
        "body{font-family:system-ui,sans-serif;inline-size:100%;min-width:0;max-inline-size:900px;margin:2rem auto;padding:0 1rem;padding:env(safe-area-inset-top) calc(1rem + env(safe-area-inset-right)) env(safe-area-inset-bottom) calc(1rem + env(safe-area-inset-left));"
        "font-size:1rem;line-height:1.5;color:var(--text);background:var(--page-bg);overflow-wrap:anywhere}"
        "main{display:grid;grid-template-columns:minmax(0,1fr);min-width:0;gap:1rem}"
        "section{min-width:0;background:var(--surface);color:var(--text);border:1px solid var(--surface-border);border-radius:10px;padding:1rem}"
        ".visually-hidden{position:absolute;inline-size:1px;block-size:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}"
        "h1,h2,h3{line-height:1.2}ul{min-width:0;padding-left:1.4rem}li{margin:.3rem 0;overflow-wrap:anywhere}"
        "table{border-collapse:collapse;inline-size:100%;margin:.75rem 0}caption{text-align:start;font-weight:700;padding:.4rem 0}"
        "th,td{text-align:start;vertical-align:top;border:1px solid var(--surface-border);padding:.5rem}thead th{background:var(--track)}"
        "tbody th{font-weight:600}dl{margin:.5rem 0}dl>div{display:grid;grid-template-columns:minmax(9rem,.4fr) minmax(0,1fr);gap:.5rem;padding:.35rem 0;border-bottom:1px solid var(--surface-border)}"
        "dt{font-weight:600}dd{margin:0;min-width:0;overflow-wrap:anywhere}"
        ":focus-visible{outline:3px solid #1d4ed8;outline-offset:3px;border-radius:2px}"
        "a:focus-visible{outline:3px solid #1d4ed8;outline-offset:3px;border-radius:2px;text-decoration:underline;text-decoration-thickness:2px}"
        ".skip-link{position:absolute;inset-inline-start:-10000px;inset-block-start:auto;width:1px;height:1px;overflow:hidden}"
        ".skip-link:focus-visible{position:static;display:inline-block;width:auto;height:auto;overflow:visible;margin:0 0 1rem;padding:.6rem .9rem;background:var(--surface);color:var(--text);border:2px solid currentColor;border-radius:4px}"
        ".muted{color:var(--muted);font-size:.9rem}.health-healthy{border-left:5px solid var(--healthy-border);background:var(--healthy-bg)}"
        ".health-warning{border-left:5px solid var(--warning-border);background:var(--warning-bg)}"
        ".health-unhealthy{border-left:5px solid var(--unhealthy-border);background:var(--unhealthy-bg)}"
        ".budget-progress{margin:.8rem 0}.budget-progress p{margin:.2rem 0}"
        ".progress-track{height:.8rem;background:var(--track);border:1px solid var(--surface-border);border-radius:999px;overflow:hidden}"
        ".progress-fill{height:100%;border-radius:999px}"
        ".progress-healthy{background:var(--healthy-fill)}.progress-warning{background:var(--warning-fill)}"
        ".progress-unhealthy{background:var(--unhealthy-fill)}.progress-unavailable{background:var(--unavailable-fill)}"
        "@media (prefers-color-scheme: dark){:root{--page-bg:#111827;--text:#f3f4f6;--muted:#d1d5db;"
        "--surface:#1f2937;--surface-border:#9ca3af;--track:#374151;--healthy-bg:#123326;--healthy-border:#4ade80;"
        "--warning-bg:#3b2f12;--warning-border:#facc15;--unhealthy-bg:#3b1d24;--unhealthy-border:#f87171;"
        "--healthy-fill:#4ade80;--warning-fill:#facc15;--unhealthy-fill:#f87171;--unavailable-fill:#9ca3af}:focus-visible{outline-color:#93c5fd}a:focus-visible{outline-color:#93c5fd}}"
        "@media (max-width: 600px){body{margin:0 auto;padding:.75rem;padding:calc(.75rem + env(safe-area-inset-top)) calc(.75rem + env(safe-area-inset-right)) calc(.75rem + env(safe-area-inset-bottom)) calc(.75rem + env(safe-area-inset-left));font-size:1rem}main{gap:.75rem}"
        "section{padding:1rem;border-radius:10px}h1{font-size:1.5rem}h2{font-size:1.2rem}h3{font-size:1.05rem}"
        "li{margin:.55rem 0;line-height:1.55}th,td{padding:.4rem}dl>div{grid-template-columns:minmax(0,1fr);gap:.15rem}.progress-track{height:1rem}}"
        "@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important;scroll-behavior:auto!important}}"
        "@media print{@page{margin:16mm}:root{color-scheme:light;--page-bg:#fff;--text:#111;--muted:#444;"
        "--surface:#fff;--surface-border:#bbb;--track:#ddd;--healthy-bg:#fff;--warning-bg:#fff;--unhealthy-bg:#fff;}"
        "body{max-inline-size:none;margin:0;padding:0;background:#fff!important;color:#111!important;font-size:10pt}"
        "main{display:block}header{break-after:avoid-page}section{background:#fff!important;color:#111!important;"
        "box-shadow:none!important;border:1px solid #bbb;border-radius:0;margin:0 0 10mm;padding:5mm;"
        "break-inside:avoid;page-break-inside:avoid}h1,h2,h3{break-after:avoid-page;page-break-after:avoid}"
        "ul,li,table,tr,dl>div,.budget-progress,.progress-track{break-inside:avoid;page-break-inside:avoid}"
        ".health-healthy,.health-warning,.health-unhealthy{background:#fff!important}"
        ".progress-track{border:1px solid #888}.progress-fill{-webkit-print-color-adjust:exact;print-color-adjust:exact}"
        "a{color:#111;text-decoration:none}}}</style>\n</head>\n<body>\n"
        '<a class="skip-link" href="#main-content">Pular para o conteúdo principal</a>'
        '<header role="banner" aria-labelledby="page-title"><h1 id="page-title">Central do Agente Muso</h1>'
        f"<p><strong>Versão do Muso:</strong> {esc(payload['version'])}</p>"
        f"<p class=\"muted\">Gerado em (UTC): {esc(payload['generated_at'])} • somente leitura • sem conteúdo de prompts</p></header>"
        '<main id="main-content" tabindex="-1" aria-labelledby="main-content-title">'
        '<h2 id="main-content-title" class="visually-hidden">Resumo operacional</h2>'
        f"<section class=\"health health-{esc(health['status'])}\" aria-labelledby=\"health-heading\"><h2 id=\"health-heading\">Saúde da central</h2>"
        f"<p><strong>Estado:</strong> {esc(health['status'])}</p>"
        f"<h3>Motivos</h3><ul>{''.join(item('Motivo', reason) for reason in health['reasons']) or '<li>Nenhum.</li>'}</ul>"
        f"<h3>Avisos</h3><ul>{''.join(item('Aviso', warning) for warning in health['warnings']) or '<li>Nenhum.</li>'}</ul></section>"
        f"<section aria-labelledby=\"official-queue-heading\"><h2 id=\"official-queue-heading\">Fila oficial</h2>{queue_rows}"
        f"<p><strong>Próxima tarefa:</strong> {esc(next_task)}</p>"
        f"<h3>Tarefas bloqueadas</h3><ul>{blocked_rows}</ul></section>"
        f"<section aria-labelledby=\"recent-completed-heading\"><h2 id=\"recent-completed-heading\">Últimas tarefas concluídas (fila oficial)</h2><ul>{recent_rows}</ul></section>"
        f"<section aria-labelledby=\"local-queue-heading\"><h2 id=\"local-queue-heading\">Fila local do CLI (separada)</h2>{local_content}</section>"
        f"<section aria-labelledby=\"memory-heading\"><h2 id=\"memory-heading\">Último registro de memória</h2>{memory_content}</section>"
        f"<section aria-labelledby=\"budget-heading\"><h2 id=\"budget-heading\">Orçamento local</h2>{budget_content}</section>"
        f"<section aria-labelledby=\"collaboration-heading\"><h2 id=\"collaboration-heading\">Última colaboração</h2>{collaboration_content}</section>"
        "</main></body>\n</html>\n"
    )
