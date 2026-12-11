"""Privacy-conscious local reports for two-provider collaboration runs.

Reports persist operational metadata by default. Prompts, credentials and model
outputs are never saved unless the caller explicitly opts into output retention.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

REPORT_SCHEMA_VERSION = 1
MAX_SAVED_OUTPUT_CHARS = 32_000
MAX_REPORT_BYTES = 512_000
_REPORT_ID = re.compile(r"collab-\d{8}T\d{6}Z-[0-9a-f]{12}\Z")
_TASK_ID = re.compile(r"TASK-\d{8}-\d{3}\Z")
_PROVIDER_NAME = re.compile(r"[a-z][a-z0-9_-]{0,39}\Z")
_FAILURE_TYPE = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,79}\Z")
_REPORT_STATUSES = {
    "in_progress",
    "completed",
    "primary_blocked",
    "primary_failed",
    "reviewer_blocked",
    "reviewer_failed",
}
_STEP_STATUSES = {"not_started", "pending", "completed", "blocked", "failed"}
_STEP_FIELDS = {
    "provider",
    "model",
    "estimated_input_tokens",
    "reported_input_tokens",
    "reserved_output_tokens",
    "reported_output_tokens",
    "status",
}
_REPORT_FIELDS = {
    "schema_version",
    "id",
    "created_at",
    "finished_at",
    "task_id",
    "max_output_tokens",
    "status",
    "primary",
    "reviewer",
    "failure_stage",
    "failure_type",
    "content_saved",
    "primary_output",
    "reviewer_output",
    "primary_output_truncated",
    "reviewer_output_truncated",
}


def _reject_duplicate_json_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise CollaborationReportError("JSON do relatório contém uma chave duplicada.")
        result[key] = value
    return result


def _reject_json_constant(value: str) -> None:
    raise CollaborationReportError(f"Valor JSON não permitido: {value}.")


class CollaborationReportError(ValueError):
    """Raised when a collaboration report is missing, unsafe or malformed."""


def utc_timestamp() -> str:
    """Return an offset-aware UTC timestamp in a stable ISO 8601 format."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def new_report_id(now: datetime | None = None) -> str:
    """Create a filesystem-safe identifier that does not expose prompt content."""
    instant = now or datetime.now(timezone.utc)
    if instant.tzinfo is None or instant.utcoffset() is None:
        raise ValueError("A data do relatório precisa incluir fuso horário.")
    stamp = instant.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"collab-{stamp}-{uuid4().hex[:12]}"


def new_collaboration_report(
    primary_provider: str,
    reviewer_provider: str,
    max_output_tokens: int,
    *,
    task_id: str | None = None,
    save_content: bool = False,
) -> dict[str, Any]:
    """Build an in-memory report skeleton; it contains no prompt or output."""
    if not _PROVIDER_NAME.fullmatch(primary_provider):
        raise CollaborationReportError("Nome do provedor primário inválido.")
    if not _PROVIDER_NAME.fullmatch(reviewer_provider):
        raise CollaborationReportError("Nome do provedor revisor inválido.")
    if isinstance(max_output_tokens, bool) or not isinstance(max_output_tokens, int) or max_output_tokens < 1:
        raise CollaborationReportError("max_output_tokens deve ser um inteiro positivo.")
    if task_id is not None and not _TASK_ID.fullmatch(task_id):
        raise CollaborationReportError("task_id deve seguir TASK-AAAAMMDD-NNN.")
    if not isinstance(save_content, bool):
        raise CollaborationReportError("save_content deve ser booleano.")

    def step(provider: str) -> dict[str, Any]:
        return {
            "provider": provider,
            "model": None,
            "estimated_input_tokens": None,
            "reported_input_tokens": None,
            "reserved_output_tokens": None,
            "reported_output_tokens": None,
            "status": "not_started",
        }

    return {
        "schema_version": REPORT_SCHEMA_VERSION,
        "id": new_report_id(),
        "created_at": utc_timestamp(),
        "finished_at": None,
        "task_id": task_id,
        "max_output_tokens": max_output_tokens,
        "status": "in_progress",
        "primary": step(primary_provider),
        "reviewer": step(reviewer_provider),
        "failure_stage": None,
        "failure_type": None,
        "content_saved": save_content,
        "primary_output": None,
        "reviewer_output": None,
        "primary_output_truncated": False,
        "reviewer_output_truncated": False,
    }


def _validate_timestamp(value: object, field: str, *, nullable: bool = False) -> None:
    if value is None and nullable:
        return
    if not isinstance(value, str):
        raise CollaborationReportError(f"Campo de data inválido: {field}.")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise CollaborationReportError(f"Campo de data inválido: {field}.") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise CollaborationReportError(f"Campo de data sem fuso horário: {field}.")


def _validate_counter(value: object, field: str, *, nullable: bool = True) -> None:
    if value is None and nullable:
        return
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise CollaborationReportError(f"Contador inválido: {field}.")


def _validate_step(step: object, field: str) -> None:
    if not isinstance(step, dict) or set(step) != _STEP_FIELDS:
        raise CollaborationReportError(f"Estrutura inválida: {field}.")
    provider = step["provider"]
    model = step["model"]
    status = step["status"]
    if not isinstance(provider, str) or not _PROVIDER_NAME.fullmatch(provider):
        raise CollaborationReportError(f"Provedor inválido: {field}.")
    if model is not None and (not isinstance(model, str) or not model.strip() or len(model) > 120):
        raise CollaborationReportError(f"Modelo inválido: {field}.")
    if not isinstance(status, str) or status not in _STEP_STATUSES:
        raise CollaborationReportError(f"Status inválido: {field}.")
    _validate_counter(step["estimated_input_tokens"], f"{field}.estimated_input_tokens")
    _validate_counter(step["reported_input_tokens"], f"{field}.reported_input_tokens")
    _validate_counter(step["reserved_output_tokens"], f"{field}.reserved_output_tokens")
    _validate_counter(step["reported_output_tokens"], f"{field}.reported_output_tokens")


def validate_collaboration_report(report: object) -> dict[str, Any]:
    """Validate the complete schema and reject unknown or contradictory states."""
    if not isinstance(report, dict) or set(report) != _REPORT_FIELDS:
        raise CollaborationReportError("Estrutura do relatório inválida ou contém campos não permitidos.")
    if (
        isinstance(report["schema_version"], bool)
        or not isinstance(report["schema_version"], int)
        or report["schema_version"] != REPORT_SCHEMA_VERSION
    ):
        raise CollaborationReportError("Versão do relatório não suportada.")
    report_id = report["id"]
    if not isinstance(report_id, str) or not _REPORT_ID.fullmatch(report_id):
        raise CollaborationReportError("ID do relatório inválido.")
    _validate_timestamp(report["created_at"], "created_at")
    _validate_timestamp(report["finished_at"], "finished_at", nullable=True)

    if report["finished_at"] is not None:
        created = datetime.fromisoformat(report["created_at"].replace("Z", "+00:00"))
        finished = datetime.fromisoformat(report["finished_at"].replace("Z", "+00:00"))
        if finished < created:
            raise CollaborationReportError("finished_at não pode anteceder created_at.")

    task_id = report["task_id"]
    if task_id is not None and (not isinstance(task_id, str) or not _TASK_ID.fullmatch(task_id)):
        raise CollaborationReportError("task_id inválido.")
    _validate_counter(report["max_output_tokens"], "max_output_tokens", nullable=False)
    if report["max_output_tokens"] < 1:
        raise CollaborationReportError("max_output_tokens deve ser positivo.")
    status = report["status"]
    if not isinstance(status, str) or status not in _REPORT_STATUSES:
        raise CollaborationReportError("Status geral do relatório inválido.")
    _validate_step(report["primary"], "primary")
    _validate_step(report["reviewer"], "reviewer")

    failure_stage = report["failure_stage"]
    if failure_stage is not None and (
        not isinstance(failure_stage, str)
        or failure_stage not in {"primary", "reviewer"}
    ):
        raise CollaborationReportError("failure_stage inválido.")
    failure_type = report["failure_type"]
    if failure_type is not None and (
        not isinstance(failure_type, str) or not _FAILURE_TYPE.fullmatch(failure_type)
    ):
        raise CollaborationReportError("failure_type inválido.")
    if (failure_stage is None) != (failure_type is None):
        raise CollaborationReportError("Etapa e classe da falha devem ser informadas juntas.")

    if not isinstance(report["content_saved"], bool):
        raise CollaborationReportError("content_saved deve ser booleano.")
    outputs = {}
    for name in ("primary_output", "reviewer_output"):
        output = report[name]
        if output is not None and (
            not isinstance(output, str) or len(output) > MAX_SAVED_OUTPUT_CHARS
        ):
            raise CollaborationReportError(f"Conteúdo inválido ou excessivo: {name}.")
        if output is not None and not report["content_saved"]:
            raise CollaborationReportError("Saídas não podem existir sem opt-in de conteúdo.")
        outputs[name] = output
    for name in ("primary_output_truncated", "reviewer_output_truncated"):
        if not isinstance(report[name], bool):
            raise CollaborationReportError(f"Indicador inválido: {name}.")
        if report[name] and (
            not report["content_saved"] or outputs[name.removesuffix("_truncated")] is None
        ):
            raise CollaborationReportError("Truncamento exige saída salva e opt-in de conteúdo.")

    primary_status = report["primary"]["status"]
    reviewer_status = report["reviewer"]["status"]
    if status == "in_progress":
        if report["finished_at"] is not None or failure_stage is not None:
            raise CollaborationReportError("Relatório em andamento não pode ter término ou falha final.")
        if primary_status not in {"not_started", "pending", "completed"}:
            raise CollaborationReportError("Etapa primária incompatível com in_progress.")
        if reviewer_status not in {"not_started", "pending"}:
            raise CollaborationReportError("Etapa revisora incompatível com in_progress.")
    else:
        if report["finished_at"] is None:
            raise CollaborationReportError("Relatório final precisa de finished_at.")
        expected = {
            "completed": ("completed", "completed", None),
            "primary_blocked": ("blocked", "not_started", "primary"),
            "primary_failed": ("failed", "not_started", "primary"),
            "reviewer_blocked": ("completed", "blocked", "reviewer"),
            "reviewer_failed": ("completed", "failed", "reviewer"),
        }[status]
        if (primary_status, reviewer_status, failure_stage) != expected:
            raise CollaborationReportError("Status geral contradiz as etapas ou a etapa de falha.")

    return report


def _report_directory(directory: str | Path | None = None) -> Path:
    if directory is not None:
        return Path(directory).expanduser().resolve()
    configured = os.getenv("MUSO_COLLAB_REPORT_DIR", "data/collaboration_reports")
    return Path(configured).expanduser().resolve()


def save_collaboration_report(
    report: dict[str, Any],
    *,
    directory: str | Path | None = None,
    replace_existing: bool = False,
) -> Path:
    """Create or atomically update one report with restrictive permissions.

    Initial publication uses a no-clobber hard link so concurrent runs or an ID
    collision cannot replace an existing report. Checkpoint updates explicitly
    opt into os.replace after verifying the target is a regular, non-symlink file.
    """
    validated = validate_collaboration_report(report)
    if not isinstance(replace_existing, bool):
        raise CollaborationReportError("replace_existing deve ser booleano.")
    payload = json.dumps(validated, ensure_ascii=False, indent=2) + "\\n"
    if len(payload.encode("utf-8")) > MAX_REPORT_BYTES:
        raise CollaborationReportError("Relatório excede o tamanho máximo permitido para gravação.")
    root = _report_directory(directory)
    try:
        root.mkdir(parents=True, exist_ok=True, mode=0o700)
        try:
            os.chmod(root, 0o700)
        except OSError:
            pass
        destination = root / f"{validated['id']}.json"
        if replace_existing:
            if destination.is_symlink() or not destination.is_file():
                raise CollaborationReportError(
                    "O relatório a atualizar não existe ou não é um arquivo regular."
                )
        elif destination.exists() or destination.is_symlink():
            raise CollaborationReportError("Já existe um relatório com esse ID.")

        descriptor, temporary_name = tempfile.mkstemp(
            prefix=f".{validated['id']}.",
            suffix=".tmp",
            dir=root,
        )
        temporary = Path(temporary_name)
        try:
            try:
                os.fchmod(descriptor, 0o600)
            except (AttributeError, OSError):
                pass
            payload = json.dumps(validated, ensure_ascii=False, indent=2) + "\n"
            with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())

            if replace_existing:
                os.replace(temporary, destination)
            elif hasattr(os, "link"):
                # Atomic and no-clobber on filesystems supporting hard links.
                try:
                    os.link(temporary, destination)
                except OSError:
                    if os.name != "nt":
                        raise
                    # Some Windows filesystems do not support hard links, but
                    # Windows rename still refuses to overwrite an existing path.
                    os.rename(temporary, destination)
            elif os.name == "nt":
                # Windows rename refuses to replace an existing path.
                os.rename(temporary, destination)
            else:
                raise CollaborationReportError(
                    "O sistema de arquivos não oferece publicação atômica sem sobrescrita."
                )
            try:
                os.chmod(destination, 0o600)
            except OSError:
                pass
        finally:
            try:
                if temporary.exists():
                    temporary.unlink()
            except OSError:
                pass
        return destination
    except FileExistsError as exc:
        raise CollaborationReportError("Já existe um relatório com esse ID.") from exc
    except CollaborationReportError:
        raise
    except OSError as exc:
        raise CollaborationReportError("Não foi possível salvar o relatório local.") from exc


def load_collaboration_report(
    report_id: str,
    *,
    directory: str | Path | None = None,
) -> dict[str, Any]:
    """Load one validated report without importing providers or touching usage data."""
    if not isinstance(report_id, str) or not _REPORT_ID.fullmatch(report_id):
        raise CollaborationReportError("ID inválido. Use o ID collab-AAAAMMDDTHHMMSSZ-xxxxxxxxxxxx.")
    root = _report_directory(directory)
    path = root / f"{report_id}.json"
    if path.is_symlink():
        raise CollaborationReportError("Relatório inválido: links simbólicos não são aceitos.")
    try:
        if not path.is_file():
            raise CollaborationReportError("Relatório não é um arquivo regular.")
        if path.stat().st_size > MAX_REPORT_BYTES:
            raise CollaborationReportError("Relatório excede o tamanho máximo permitido.")
        raw = path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise CollaborationReportError("Relatório não encontrado.") from exc
    except CollaborationReportError:
        raise
    except (OSError, UnicodeError) as exc:
        raise CollaborationReportError("Não foi possível ler o relatório local.") from exc
    try:
        report = json.loads(
            raw,
            object_pairs_hook=_reject_duplicate_json_keys,
            parse_constant=_reject_json_constant,
        )
    except json.JSONDecodeError as exc:
        raise CollaborationReportError("Arquivo de relatório contém JSON inválido.") from exc
    validated = validate_collaboration_report(report)
    if validated["id"] != report_id:
        raise CollaborationReportError("ID interno não corresponde ao nome do arquivo.")
    return validated


def render_collaboration_report(
    report_id: str,
    *,
    summary: bool = False,
    directory: str | Path | None = None,
) -> str:
    """Render a mobile-friendly, read-only summary of one stored collaboration."""
    report = load_collaboration_report(report_id, directory=directory)
    primary = report["primary"]
    reviewer = report["reviewer"]

    def describe_step(label: str, step: dict[str, Any]) -> list[str]:
        return [
            f"{label}: {step['provider']} — {step['status']}",
            f"  Modelo: {step['model'] or 'não iniciado'}",
            (
                "  Tokens: "
                f"entrada estimada={step['estimated_input_tokens'] if step['estimated_input_tokens'] is not None else 'n/d'}; "
                f"entrada reportada={step['reported_input_tokens'] if step['reported_input_tokens'] is not None else 'n/d'}; "
                f"saída reservada={step['reserved_output_tokens'] if step['reserved_output_tokens'] is not None else 'n/d'}; "
                f"saída reportada={step['reported_output_tokens'] if step['reported_output_tokens'] is not None else 'n/d'}"
            ),
        ]

    lines = [
        "RELATÓRIO DE COLABORAÇÃO",
        f"ID: {report['id']}",
        f"Status: {report['status']}",
        f"Início (UTC): {report['created_at']}",
        f"Fim (UTC): {report['finished_at'] or 'não registrado'}",
        f"Tarefa: {report['task_id'] or 'não vinculada'}",
        f"Limite de saída por chamada: {report['max_output_tokens']} tokens",
    ]
    lines.extend(describe_step("Análise primária", primary))
    lines.extend(describe_step("Revisão", reviewer))
    if report["failure_stage"]:
        lines.append(
            f"Falha: etapa={report['failure_stage']}; tipo={report['failure_type'] or 'não registrado'}"
        )
    lines.append(f"Conteúdo das saídas salvo: {'sim (opt-in)' if report['content_saved'] else 'não'}")

    if not summary and report["content_saved"]:
        if report["primary_output"] is not None:
            lines.extend(["", "SAÍDA PRIMÁRIA", report["primary_output"]])
            if report["primary_output_truncated"]:
                lines.append("[saída truncada no limite local]")
        if report["reviewer_output"] is not None:
            lines.extend(["", "SAÍDA DO REVISOR", report["reviewer_output"]])
            if report["reviewer_output_truncated"]:
                lines.append("[saída truncada no limite local]")
    return "\n".join(lines)
