"""Read-only local dashboard for the official Markdown queue and memory."""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

_STATUS_RE = re.compile(r"^\s*-\s*\[([ ~x!])\]\s*(.*?)\s*$", re.IGNORECASE)
_MEMORY_HEADING_RE = re.compile(r"^##\s+(M-\d{8}-\d{3}\b.*)$")
_FIELD_RE = re.compile(r"^-\s*(Status|Próximo passo|Bloqueios):\s*(.*)$", re.IGNORECASE)


class CentralReadError(Exception):
    """Raised when the official local central files cannot be read."""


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


def render_central_dashboard(root: str | Path = ".") -> str:
    """Render a deterministic summary without network access or filesystem writes."""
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
    lines.extend(["", "Último registro de memória:", _latest_memory_record(memory_text)])
    return "\n".join(lines)
