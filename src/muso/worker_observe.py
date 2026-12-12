"""Read-only observation of the official queue and local budget ledger."""

from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_TASK_LINE = re.compile(r"^\s*-\s*\[([ x~!])\]\s*\[(TASK-[A-Z0-9-]+)\]\s*(.*)$")
_COUNTERS = (
    "calls",
    "estimated_input_tokens",
    "reserved_output_tokens",
    "reported_input_tokens",
    "reported_output_tokens",
    "failed_calls",
)
_DEFAULT_LIMITS = {
    "calls_per_day": 10,
    "input_tokens_per_day": 12_000,
    "output_tokens_per_day": 2_048,
}


class ObservationError(ValueError):
    """Raised when an official observation source is malformed."""


def read_queue(path: str | Path) -> dict[str, Any]:
    """Validate queue task records and return counts plus at most one candidate."""
    source = Path(path)
    if not source.is_file():
        raise ObservationError(f"Fila oficial ausente: {source}")
    tasks: list[dict[str, str]] = []
    seen: set[str] = set()
    for line_number, line in enumerate(source.read_text(encoding="utf-8").splitlines(), 1):
        if "[TASK-" not in line:
            continue
        match = _TASK_LINE.match(line)
        if match is None:
            raise ObservationError(f"Registro de tarefa inválido na linha {line_number}.")
        marker, task_id, title = match.groups()
        if task_id in seen:
            raise ObservationError(f"Identificador duplicado na fila: {task_id}.")
        seen.add(task_id)
        status = {" ": "pending", "x": "done", "~": "in_progress", "!": "blocked"}[marker]
        tasks.append({"id": task_id, "title": title.strip(), "status": status})

    counts = {status: 0 for status in ("pending", "in_progress", "done", "blocked")}
    for task in tasks:
        counts[task["status"]] += 1
    candidates = [task for task in tasks if task["status"] == "pending"]
    selected = candidates[0] if counts["in_progress"] == 0 and candidates else None
    return {
        "valid": True,
        "total": len(tasks),
        "counts": counts,
        "active_count": counts["in_progress"],
        "pending_count": len(candidates),
        "selected": selected,
    }


def read_budget(path: str | Path, *, today: str | None = None) -> dict[str, Any]:
    """Read and validate the privacy-preserving budget ledger without writing it."""
    source = Path(path)
    if not source.is_file():
        return {
            "valid": False,
            "status": "unavailable",
            "reason": f"Ledger ausente: {source} (o arquivo local é ignorado pelo Git).",
        }
    try:
        raw = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return {"valid": False, "status": "invalid", "reason": f"Ledger ilegível/inválido: {exc}"}
    if not isinstance(raw, dict) or raw.get("version") != 1 or not isinstance(raw.get("days"), dict):
        return {"valid": False, "status": "invalid", "reason": "Formato do ledger inválido; esperado version=1 e days."}

    day = today or datetime.now(timezone.utc).date().isoformat()
    daily = raw["days"].get(day, {"providers": {}})
    if not isinstance(daily, dict) or not isinstance(daily.get("providers", {}), dict):
        return {"valid": False, "status": "invalid", "reason": "Registro diário/estrutura de provedores inválido."}

    totals = {field: 0 for field in _COUNTERS}
    for provider, entry in daily.get("providers", {}).items():
        if not isinstance(provider, str) or not isinstance(entry, dict):
            return {"valid": False, "status": "invalid", "reason": "Registro de provedor inválido."}
        for field in _COUNTERS:
            value = entry.get(field, 0)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                return {"valid": False, "status": "invalid", "reason": f"Contador {field} inválido."}
            totals[field] += value

    totals["effective_input_tokens"] = max(totals["estimated_input_tokens"], totals["reported_input_tokens"])
    totals["effective_output_tokens"] = max(totals["reserved_output_tokens"], totals["reported_output_tokens"])
    limits = dict(_DEFAULT_LIMITS)
    usage = {
        "calls": totals["calls"],
        "input_tokens": totals["effective_input_tokens"],
        "output_tokens": totals["effective_output_tokens"],
    }
    ceilings = {
        "calls": limits["calls_per_day"],
        "input_tokens": limits["input_tokens_per_day"],
        "output_tokens": limits["output_tokens_per_day"],
    }
    exhausted = [name for name, value in usage.items() if value >= ceilings[name]]
    warnings = [
        name for name, value in usage.items()
        if value * 100 >= ceilings[name] * 80 and value < ceilings[name]
    ]
    return {
        "valid": True,
        "status": "exhausted" if exhausted else ("warning" if warnings else "healthy"),
        "date_utc": day,
        "usage": usage,
        "limits": ceilings,
        "exhausted": exhausted,
        "warnings": warnings,
    }


def render_report(
    queue_path: str | Path,
    budget_path: str | Path,
    *,
    generated_at: datetime | None = None,
) -> str:
    """Produce a Markdown observation report; never mutates queue or budget."""
    stamp = (generated_at or datetime.now(timezone.utc)).astimezone(timezone.utc)
    lines = [
        "# Muso Worker — relatório de observação",
        "",
        f"- Gerado em UTC: {stamp.isoformat(timespec='seconds')}",
        "- Modo: observação/planejamento somente leitura",
        f"- Fila oficial: {queue_path}",
        f"- Orçamento: {budget_path}",
        "- Alteração de estado da fila: nenhuma",
        "- Chamada a provedor externo: nenhuma",
        "- Execução de código gerado: nenhuma",
        "- PR de execução: nenhuma",
        "",
    ]
    try:
        queue = read_queue(queue_path)
    except (OSError, UnicodeError, ObservationError) as exc:
        lines.extend(["## Fila", "- Estado: inválido/bloqueado", f"- Motivo: {exc}", ""])
        queue = None
    if queue is not None:
        counts = queue["counts"]
        selected = queue["selected"]
        lines.extend([
            "## Fila",
            "- Estado: válido",
            f"- Tarefas: {queue['total']}",
            f"- Pendentes: {counts['pending']}; em andamento: {counts['in_progress']}; concluídas: {counts['done']}; bloqueadas: {counts['blocked']}",
            f"- Tarefa candidata: {selected['id']}" if selected else "- Tarefa candidata: nenhuma",
            "- Política: no máximo uma pendente, e somente se não houver tarefa em andamento.",
            "",
        ])

    budget = read_budget(budget_path, today=stamp.date().isoformat())
    lines.extend(["## Orçamento", f"- Estado: {budget['status']}"])
    if budget["valid"]:
        lines.extend([
            f"- Data UTC: {budget['date_utc']}",
            f"- Chamadas: {budget['usage']['calls']}/{budget['limits']['calls']}",
            f"- Tokens de entrada: {budget['usage']['input_tokens']}/{budget['limits']['input_tokens']}",
            f"- Tokens de saída: {budget['usage']['output_tokens']}/{budget['limits']['output_tokens']}",
            f"- Limites esgotados: {', '.join(budget['exhausted']) or 'nenhum'}",
            f"- Avisos (>=80%): {', '.join(budget['warnings']) or 'nenhum'}",
        ])
    else:
        lines.append(f"- Motivo: {budget['reason']}")

    eligible = (
        queue is not None
        and budget["valid"]
        and budget["status"] != "exhausted"
        and queue["selected"] is not None
    )
    lines.extend([
        "",
        "## Resultado do ciclo",
        f"- Elegibilidade observacional: {'uma tarefa candidata' if eligible else 'nenhuma tarefa elegível'}",
        "- Próxima ação: somente revisão humana; nenhum estado será alterado.",
        "- Ativação agendada: bloqueada por padrão; exige autorização separada de Thiago e variável explícita do repositório.",
    ])
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--queue", default="CENTRAL/QUEUE.md")
    parser.add_argument("--budget", default="data/usage.json")
    args = parser.parse_args()
    print(render_report(args.queue, args.budget), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
