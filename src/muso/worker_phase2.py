"""Fail-closed budget preflight for the future Phase 2 worker.

This module reserves usage against an existing local ledger. It does not
construct a provider, read credentials, or perform network requests.
"""
from __future__ import annotations

from .budget import UsageBudget, UsageBudgetError, UsageReservation
import json
import re

_ALLOWED_PROVIDERS = frozenset({"groq", "gemini"})


def reserve_phase2_provider_call(
    budget: UsageBudget,
    *,
    provider: str,
    system_prompt: str,
    user_prompt: str,
    max_output_tokens: int,
) -> UsageReservation:
    """Validate the pre-existing ledger and reserve before a provider call.

    Call this immediately before (and always before) the selected provider's
    generate method. This function never calls a provider or the network.
    """
    if not isinstance(budget, UsageBudget):
        raise TypeError("budget deve ser uma instância de UsageBudget.")

    if not isinstance(provider, str):
        raise UsageBudgetError("Provedor não aprovado; chamada bloqueada.")
    selected_provider = provider.strip().lower()
    if selected_provider not in _ALLOWED_PROVIDERS:
        raise UsageBudgetError("Provedor não aprovado; chamada bloqueada.")

    if not budget.storage_path.is_file():
        raise UsageBudgetError(
            "Ledger local preexistente ausente; chamada bloqueada para segurança."
        )

    # Validate the pre-existing file without creating one, then persist the
    # full call/token reservation before any HTTP request.
    budget.snapshot()
    return budget.reserve(
        selected_provider,
        system_prompt,
        user_prompt,
        max_output_tokens,
    )



def _strip_generated_wrappers(value: str) -> str:
    """Remove a BOM, surrounding whitespace, and one complete Markdown fence."""
    value = value.strip()
    if value.startswith("\ufeff"):
        value = value[1:].strip()
    fence = chr(96) * 3
    if value.startswith(fence):
        lines = value.splitlines()
        if len(lines) >= 3 and lines[-1].strip() == fence:
            value = "\n".join(lines[1:-1]).strip()
    value = value.strip()
    if value.startswith("\ufeff"):
        value = value[1:].strip()
    return value


def _unescape_json_whitespace_outside_strings(value: str) -> str:
    """Turn literal \\n/\\r/\\t sequences into whitespace only outside JSON strings."""
    output = []
    in_string = False
    escaped = False
    index = 0
    replacements = {"n": "\n", "r": "\r", "t": "\t"}
    while index < len(value):
        char = value[index]
        if in_string:
            output.append(char)
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            index += 1
            continue
        if char == '"':
            in_string = True
            output.append(char)
            index += 1
            continue
        if char == "\\" and index + 1 < len(value) and value[index + 1] in replacements:
            output.append(replacements[value[index + 1]])
            index += 2
            continue
        output.append(char)
        index += 1
    return "".join(output)


def parse_generated_json(value: str):
    """Parse generated JSON with bounded recovery for common serialization wrappers."""
    if not isinstance(value, str):
        raise TypeError("generated JSON must be text")
    candidate = _strip_generated_wrappers(value)
    last_error = None
    for _attempt in range(4):
        try:
            parsed = json.loads(candidate)
        except json.JSONDecodeError as exc:
            last_error = exc
            recovered = _unescape_json_whitespace_outside_strings(candidate)
            if recovered != candidate:
                candidate = recovered
                continue
            raise last_error
        if isinstance(parsed, str):
            nested = _strip_generated_wrappers(parsed)
            if nested != parsed or (
                nested != candidate and nested.startswith(("{", "["))
            ):
                candidate = nested
                continue
        return parsed
    if last_error is not None:
        raise last_error
    raise ValueError("generated JSON recovery exhausted")


def sanitized_failed_bytes_hex(value: str, *sensitive_values: str) -> tuple[int, str]:
    """Return the full UTF-8 hex dump after redacting prompts and credential patterns."""
    sanitized = value
    for sensitive in sensitive_values:
        if isinstance(sensitive, str) and sensitive:
            sanitized = sanitized.replace(sensitive, "[REDACTED]")
    sanitized = re.sub(r"(?i)\bBearer\s+[^\s,;]+", "Bearer [REDACTED]", sanitized)
    sanitized = re.sub(r"(?i)\bgsk_[A-Za-z0-9_-]{8,}\b", "[REDACTED]", sanitized)
    sanitized = re.sub(r"(?i)\bAIza[0-9A-Za-z_-]{20,}\b", "[REDACTED]", sanitized)
    sanitized = re.sub(
        r"(?i)(?:x-goog-api-key|api[_-]?key)\s*[:=]\s*['\"]?[^\s,'\"]+",
        "[REDACTED]",
        sanitized,
    )
    raw = sanitized.encode("utf-8", errors="replace")
    return len(raw), raw.hex()
