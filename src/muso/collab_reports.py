"""Privacy-conscious, local reports for two-provider collaborations."""

from __future__ import annotations

import json
import os
import re
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

_REPORT_ID = re.compile(r"C-[0-9a-f]{32}")
_PROVIDER_NAME = re.compile(r"[a-z0-9][a-z0-9._-]{0,39}")
_ERROR_TYPE = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,79}")
_ALLOWED_STATUSES = {"in_progress", "completed", "partial", "failed", "blocked"}
_ALLOWED_STEP_STATUSES = {"pending", "running", "succeeded", "failed", "blocked"}
_MAX_REPORT_BYTES = 40_000
_MAX_OUTPUT_CHARS = 12_000
_TOP_LEVEL_FIELDS = {
    "schema_version", "id", "created_at", "updated_at", "status",
    "content_saved", "primary", "reviewer",
}
_STEP_FIELDS = {
    "provider", "model", "status", "estimated_input_tokens",
    "reserved_output_tokens", "reported_input_tokens", "reported_output_tokens",
    "started_at", "finished_at", "error_type",
}


class CollaborationReportError(ValueError):
    """Raised when a local collaboration report cannot be safely stored or read."""


def utc_now() -> str:
    """Return a timezone-aware UTC timestamp in ISO-8601 form."""
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _valid_timestamp(value: Any, *, allow_none: bool = True) -> bool:
    if value is None:
        return allow_none
    if not isinstance(value, str) or len(value) > 40:
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.tzinfo is not None


def _valid_counter(value: Any, *, allow_none: bool = True) -> bool:
    if value is None:
        return allow_none
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise CollaborationReportError("JSON do relatório contém uma chave duplicada.")
        result[key] = value
    return result


def _reject_json_constant(_value: str) -> None:
    raise CollaborationReportError("JSON do relatório contém um valor não permitido.")


def _new_step(
    provider: str,
    *,
    estimated_input_tokens: int | None,
    reserved_output_tokens: int,
    save_content: bool,
) -> dict[str, Any]:
    step: dict[str, Any] = {
        "provider": provider,
        "model": None,
        "status": "pending",
        "estimated_input_tokens": estimated_input_tokens,
        "reserved_output_tokens": None,  # set only after UsageBudget.reserve succeeds
        "reported_input_tokens": None,
        "reported_output_tokens": None,
        "started_at": None,
        "finished_at": None,
        "error_type": None,
    }
    if save_content:
        step["output"] = None
        step["output_truncated"] = False
    return step


def _validate_report(record: Any) -> None:
    if not isinstance(record, dict) or set(record) != _TOP_LEVEL_FIELDS:
        raise CollaborationReportError("Estrutura do relatório inválida.")
    version = record.get("schema_version")
    if isinstance(version, bool) or version != 1:
        raise CollaborationReportError("Versão do relatório não suportada.")
    report_id = record.get("id")
    if not isinstance(report_id, str) or not _REPORT_ID.fullmatch(report_id):
        raise CollaborationReportError("ID do relatório inválido.")
    if not _valid_timestamp(record.get("created_at"), allow_none=False):
        raise CollaborationReportError("Data de criação do relatório inválida.")
    if not _valid_timestamp(record.get("updated_at"), allow_none=False):
        raise CollaborationReportError("Data de atualização do relatório inválida.")
    status = record.get("status")
    if not isinstance(status, str) or status not in _ALLOWED_STATUSES:
        raise CollaborationReportError("Status do relatório inválido.")
    if not isinstance(record.get("content_saved"), bool):
        raise CollaborationReportError("Indicador de conteúdo persistido inválido.")

    for step_name in ("primary", "reviewer"):
        step = record.get(step_name)
        expected = set(_STEP_FIELDS)
        if record["content_saved"]:
            expected.update({"output", "output_truncated"})
        if not isinstance(step, dict) or set(step) != expected:
            raise CollaborationReportError(f"Estrutura da etapa {step_name} inválida.")
        provider = step.get("provider")
        if not isinstance(provider, str) or not _PROVIDER_NAME.fullmatch(provider):
            raise CollaborationReportError(f"Provedor inválido na etapa {step_name}.")
        model = step.get("model")
        if model is not None and (
            not isinstance(model, str) or not model.strip() or len(model) > 128
        ):
            raise CollaborationReportError(f"Modelo inválido na etapa {step_name}.")
        step_status = step.get("status")
        if not isinstance(step_status, str) or step_status not in _ALLOWED_STEP_STATUSES:
            raise CollaborationReportError(f"Status inválido na etapa {step_name}.")
        for field in (
            "estimated_input_tokens", "reserved_output_tokens",
            "reported_input_tokens", "reported_output_tokens",
        ):
            if not _valid_counter(step.get(field)):
                raise CollaborationReportError(f"Contador inválido em {step_name}.{field}.")
        for field in ("started_at", "finished_at"):
            if not _valid_timestamp(step.get(field)):
                raise CollaborationReportError(f"Data inválida em {step_name}.{field}.")
        error_type = step.get("error_type")
        if error_type is not None and (
            not isinstance(error_type, str) or not _ERROR_TYPE.fullmatch(error_type)
        ):
            raise CollaborationReportError(f"Tipo de erro inválido em {step_name}.")
        if record["content_saved"]:
            output = step.get("output")
            if output is not None and (
                not isinstance(output, str) or len(output) > _MAX_OUTPUT_CHARS
            ):
                raise CollaborationReportError(f"Saída excede o limite em {step_name}.")
            if not isinstance(step.get("output_truncated"), bool):
                raise CollaborationReportError(f"Indicador de truncamento inválido em {step_name}.")


class CollaborationReportStore:
    """Atomic local JSON store. It never accepts or writes request prompts."""

    def __init__(
        self,
        directory: str | Path | None = None,
        *,
        id_factory: Callable[[], str] | None = None,
    ) -> None:
        configured = directory or os.getenv("MUSO_COLLAB_REPORT_DIR", "data/collab-reports")
        self.directory = Path(configured).expanduser().resolve()
        self._id_factory = id_factory or (lambda: uuid.uuid4().hex)

    @classmethod
    def from_environment(cls) -> "CollaborationReportStore":
        return cls()

    def create(
        self,
        *,
        primary_provider: str,
        reviewer_provider: str,
        primary_estimated_input_tokens: int,
        max_output_tokens: int,
        save_content: bool = False,
    ) -> dict[str, Any]:
        raw_id = self._id_factory()
        if not isinstance(raw_id, str) or not re.fullmatch(r"[0-9a-f]{32}", raw_id):
            raise CollaborationReportError("Gerador de ID do relatório retornou valor inválido.")
        now = utc_now()
        record: dict[str, Any] = {
            "schema_version": 1,
            "id": f"C-{raw_id}",
            "created_at": now,
            "updated_at": now,
            "status": "in_progress",
            "content_saved": save_content is True,
            "primary": _new_step(
                primary_provider,
                estimated_input_tokens=primary_estimated_input_tokens,
                reserved_output_tokens=max_output_tokens,
                save_content=save_content is True,
            ),
            "reviewer": _new_step(
                reviewer_provider,
                estimated_input_tokens=None,
                reserved_output_tokens=max_output_tokens,
                save_content=save_content is True,
            ),
        }
        self._write(record, create_only=True)
        return record

    def update(self, record: dict[str, Any]) -> None:
        record["updated_at"] = utc_now()
        self._write(record, create_only=False)

    def load(self, report_id: str) -> dict[str, Any]:
        if not isinstance(report_id, str) or not _REPORT_ID.fullmatch(report_id):
            raise CollaborationReportError("ID inválido. Use C- seguido de 32 caracteres hexadecimais.")
        path = self.directory / f"{report_id}.json"
        try:
            if path.is_symlink():
                raise CollaborationReportError("O relatório não pode ser um link simbólico.")
            if path.stat().st_size > _MAX_REPORT_BYTES:
                raise CollaborationReportError("Arquivo de relatório excede o limite de tamanho.")
            record = json.loads(
                path.read_text(encoding="utf-8"),
                object_pairs_hook=_reject_duplicate_keys,
                parse_constant=_reject_json_constant,
            )
        except CollaborationReportError:
            raise
        except FileNotFoundError:
            raise CollaborationReportError(f"Relatório não encontrado: {report_id}.") from None
        except (OSError, UnicodeError, json.JSONDecodeError, TypeError, ValueError):
            raise CollaborationReportError("Não foi possível ler o JSON do relatório.") from None
        _validate_report(record)
        if record["id"] != report_id:
            raise CollaborationReportError("ID do conteúdo não corresponde ao nome do arquivo.")
        return record

    def _write(self, record: dict[str, Any], *, create_only: bool) -> None:
        _validate_report(record)
        encoded = json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True).encode("utf-8")
        if len(encoded) > _MAX_REPORT_BYTES:
            raise CollaborationReportError("Relatório excede o limite de tamanho.")

        temporary_path: Path | None = None
        lock_path: Path | None = None
        lock_created = False
        try:
            self.directory.mkdir(parents=True, exist_ok=True)
            if os.name != "nt":
                try:
                    self.directory.chmod(0o700)
                except OSError:
                    pass
            with tempfile.NamedTemporaryFile(
                mode="wb", prefix=".collab-", suffix=".tmp",
                dir=self.directory, delete=False,
            ) as handle:
                temporary_path = Path(handle.name)
                if os.name != "nt":
                    try:
                        os.chmod(temporary_path, 0o600)
                    except OSError:
                        pass
                handle.write(encoded)
                handle.flush()
                os.fsync(handle.fileno())

            destination = self.directory / f"{record['id']}.json"
            if create_only:
                lock_path = self.directory / f".{record['id']}.lock"
                try:
                    descriptor = os.open(
                        lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600
                    )
                    lock_created = True
                    os.close(descriptor)
                except FileExistsError:
                    raise CollaborationReportError(
                        "Colisão de ID: outro processo está criando este relatório."
                    ) from None
                if destination.exists():
                    raise CollaborationReportError("Colisão de ID: o relatório já existe.")
            os.replace(temporary_path, destination)
            temporary_path = None
        except CollaborationReportError:
            raise
        except OSError:
            raise CollaborationReportError(
                "Falha ao gravar o relatório local de forma atômica."
            ) from None
        finally:
            if temporary_path is not None:
                try:
                    temporary_path.unlink(missing_ok=True)
                except OSError:
                    pass
            if lock_created and lock_path is not None:
                try:
                    lock_path.unlink(missing_ok=True)
                except OSError:
                    pass


def render_collaboration_report(
    report_id: str,
    *,
    summary: bool = False,
    report_dir: str | Path | None = None,
) -> str:
    """Read one local report without provider imports, network access or writes."""
    record = CollaborationReportStore(report_dir).load(report_id)

    def render_step(label: str, step: dict[str, Any]) -> list[str]:
        model = step["model"] or "não informado"
        estimated = step["estimated_input_tokens"]
        reported_input = step["reported_input_tokens"]
        reported_output = step["reported_output_tokens"]
        reserved = step["reserved_output_tokens"]
        lines = [
            f"{label}: {step['provider']} / {model}",
            f"Status: {step['status']}",
            f"Tokens: entrada estimada={estimated if estimated is not None else 'não informado'}; "
            f"entrada reportada={reported_input if reported_input is not None else 'não informado'}; "
            f"saída reservada={reserved if reserved is not None else 'não reservada'}; saída reportada={reported_output if reported_output is not None else 'não informado'}",
            f"Início UTC: {step['started_at'] or 'não iniciado'}",
            f"Fim UTC: {step['finished_at'] or 'não concluído'}",
        ]
        if step["error_type"]:
            lines.append(f"Tipo de erro: {step['error_type']} (mensagem omitida)")
        if not summary and record["content_saved"] and step.get("output") is not None:
            lines.extend(["Saída persistida:", step["output"]])
            if step["output_truncated"]:
                lines.append("[saída truncada pelo limite local]")
        return lines

    lines = [
        "RELATÓRIO DE COLABORAÇÃO",
        f"ID: {record['id']}",
        f"Status geral: {record['status']}",
        f"Criado em (UTC): {record['created_at']}",
        f"Atualizado em (UTC): {record['updated_at']}",
        f"Conteúdo das respostas: {'persistido por opção explícita' if record['content_saved'] else 'não persistido'}",
        "",
        *render_step("ANÁLISE PRIMÁRIA", record["primary"]),
        "",
        *render_step("REVISÃO", record["reviewer"]),
    ]
    if not record["content_saved"] and not summary:
        lines.extend(["", "Privacidade: prompts nunca são persistidos; as saídas também foram omitidas."])
    elif record["content_saved"] and summary:
        lines.extend(["", "Use sem --summary para ver as saídas que foram salvas explicitamente."])
    return "\n".join(lines)
