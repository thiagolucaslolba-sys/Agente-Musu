"""Local token/call budget with privacy-preserving usage counters.

Only dates, provider names, call counts and token counters are persisted.
Prompts, generated text, API keys and other credentials are never written.
"""

from __future__ import annotations

import json
import os
import tempfile
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

_COUNTER_FIELDS = (
    "calls",
    "estimated_input_tokens",
    "reserved_output_tokens",
    "reported_input_tokens",
    "reported_output_tokens",
    "failed_calls",
)


class UsageBudgetError(RuntimeError):
    """Raised for invalid budget configuration or unreadable usage state."""


class BudgetExceededError(UsageBudgetError):
    """Raised before a provider call would exceed a local budget."""


@dataclass(frozen=True, slots=True)
class BudgetLimits:
    calls_per_day: int = 10
    input_tokens_per_day: int = 12_000
    output_tokens_per_day: int = 2_048
    output_tokens_per_call: int = 512

    def __post_init__(self) -> None:
        for field_name, value in asdict(self).items():
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{field_name} deve ser um inteiro positivo.")


@dataclass(frozen=True, slots=True)
class UsageReservation:
    """A reservation created before the network request."""

    day: str
    provider: str


def estimate_input_tokens(system_prompt: str, user_prompt: str) -> int:
    """Return a conservative local estimate; provider usage is recorded separately."""
    if not isinstance(system_prompt, str) or not isinstance(user_prompt, str):
        raise ValueError("Os prompts devem ser textos.")
    byte_count = len(system_prompt.encode("utf-8")) + len(user_prompt.encode("utf-8"))
    return max(1, (byte_count + 2) // 3)


class UsageBudget:
    """Daily cross-provider budget with an atomic, prompt-free local ledger.

    The ledger is intended for sequential CLI use. It reserves an entire
    requested output allowance before a call and never refunds failed calls,
    because a timeout or provider error may happen after the provider received
    the request. Input-token checks use a conservative estimate; API-reported
    usage is stored separately and also included in future limit checks.
    """

    def __init__(
        self,
        storage_path: str | Path = "data/usage.json",
        *,
        limits: BudgetLimits | None = None,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self.storage_path = Path(storage_path).expanduser().resolve()
        self.limits = limits or BudgetLimits()
        self._clock = clock or (lambda: datetime.now(timezone.utc))

    @classmethod
    def from_environment(
        cls, *, storage_path: str | Path | None = None
    ) -> "UsageBudget":
        """Build the local budget from safe numeric environment settings."""
        def read_limit(name: str, default: int) -> int:
            raw = os.getenv(name, str(default)).strip()
            try:
                value = int(raw)
            except ValueError as exc:
                raise UsageBudgetError(f"{name} deve ser um inteiro positivo.") from exc
            if value < 1:
                raise UsageBudgetError(f"{name} deve ser um inteiro positivo.")
            return value

        limits = BudgetLimits(
            calls_per_day=read_limit("MUSO_MAX_CALLS_PER_DAY", 10),
            input_tokens_per_day=read_limit("MUSO_MAX_INPUT_TOKENS_PER_DAY", 12_000),
            output_tokens_per_day=read_limit("MUSO_MAX_OUTPUT_TOKENS_PER_DAY", 2_048),
            output_tokens_per_call=read_limit(
                "MUSO_MAX_OUTPUT_TOKENS_PER_CALL", 512
            ),
        )
        path = storage_path if storage_path is not None else os.getenv(
            "MUSO_USAGE_FILE", "data/usage.json"
        )
        return cls(path, limits=limits)

    @staticmethod
    def _clean_provider(provider: str) -> str:
        clean_provider = provider.strip().lower() if isinstance(provider, str) else ""
        if not clean_provider or len(clean_provider) > 40:
            raise UsageBudgetError("Nome do provedor inválido.")
        return clean_provider

    def _validate_max_output_tokens(self, max_output_tokens: int) -> None:
        if (
            isinstance(max_output_tokens, bool)
            or not isinstance(max_output_tokens, int)
            or max_output_tokens < 1
        ):
            raise UsageBudgetError("max_output_tokens deve ser um inteiro positivo.")
        if max_output_tokens > self.limits.output_tokens_per_call:
            raise BudgetExceededError(
                "Orçamento bloqueou a chamada: limite por chamada é "
                f"{self.limits.output_tokens_per_call} tokens de saída."
            )

    def _daily_budget_error(
        self,
        totals: dict[str, int],
        estimated_input: int,
        max_output_tokens: int,
    ) -> BudgetExceededError | None:
        """Return the first daily-limit violation without changing the ledger."""
        if totals["calls"] + 1 > self.limits.calls_per_day:
            return BudgetExceededError(
                f"Orçamento diário atingido: máximo de {self.limits.calls_per_day} chamadas."
            )
        if (
            totals["effective_input_tokens"] + estimated_input
            > self.limits.input_tokens_per_day
        ):
            return BudgetExceededError(
                "Orçamento diário de tokens de entrada atingido; chamada bloqueada."
            )
        if (
            totals["effective_output_tokens"] + max_output_tokens
            > self.limits.output_tokens_per_day
        ):
            return BudgetExceededError(
                "Orçamento diário de tokens de saída atingido; chamada bloqueada."
            )
        return None

    def preview(
        self,
        provider: str,
        system_prompt: str,
        user_prompt: str,
        max_output_tokens: int,
    ) -> dict[str, object]:
        """Preview a request against today's budget without reserving or writing usage."""
        clean_provider = self._clean_provider(provider)
        if (
            isinstance(max_output_tokens, bool)
            or not isinstance(max_output_tokens, int)
            or max_output_tokens < 1
        ):
            raise UsageBudgetError("max_output_tokens deve ser um inteiro positivo.")

        estimated_input = estimate_input_tokens(system_prompt, user_prompt)
        snapshot = self.snapshot()
        totals = snapshot["totals"]
        if max_output_tokens > self.limits.output_tokens_per_call:
            error = BudgetExceededError(
                "Orçamento bloqueou a chamada: limite por chamada é "
                f"{self.limits.output_tokens_per_call} tokens de saída."
            )
        else:
            error = self._daily_budget_error(totals, estimated_input, max_output_tokens)
        return {
            "provider": clean_provider,
            "estimated_input_tokens": estimated_input,
            "max_output_tokens": max_output_tokens,
            "snapshot": snapshot,
            "allowed": error is None,
            "reason": str(error) if error is not None else None,
        }

    def reserve(
        self,
        provider: str,
        system_prompt: str,
        user_prompt: str,
        max_output_tokens: int,
    ) -> UsageReservation:
        """Persist the call/token reservation before any provider network call."""
        clean_provider = self._clean_provider(provider)
        self._validate_max_output_tokens(max_output_tokens)

        estimated_input = estimate_input_tokens(system_prompt, user_prompt)
        day = self._today()
        data = self._read()
        daily = data["days"].setdefault(day, {"providers": {}})
        if not isinstance(daily, dict):
            raise UsageBudgetError("Registro diário inválido; orçamento bloqueado.")
        totals = self._totals(daily)
        error = self._daily_budget_error(totals, estimated_input, max_output_tokens)
        if error is not None:
            raise error

        entry = self._provider_entry(daily, clean_provider)
        entry["calls"] += 1
        entry["estimated_input_tokens"] += estimated_input
        entry["reserved_output_tokens"] += max_output_tokens
        self._write(data)
        return UsageReservation(day=day, provider=clean_provider)

    def record_result(
        self,
        reservation: UsageReservation,
        *,
        input_tokens: int | None,
        output_tokens: int | None,
    ) -> None:
        """Record only numeric usage metadata returned by the provider."""
        data = self._read()
        daily = data["days"].get(reservation.day)
        if not isinstance(daily, dict):
            raise UsageBudgetError("Reserva de orçamento não encontrada.")
        entry = self._provider_entry(daily, reservation.provider, create=False)
        entry["reported_input_tokens"] += self._valid_usage(input_tokens)
        entry["reported_output_tokens"] += self._valid_usage(output_tokens)
        self._write(data)

    def record_failure(self, reservation: UsageReservation) -> None:
        """Count a failed attempt without refunding its conservative reservation."""
        data = self._read()
        daily = data["days"].get(reservation.day)
        if not isinstance(daily, dict):
            raise UsageBudgetError("Reserva de orçamento não encontrada.")
        entry = self._provider_entry(daily, reservation.provider, create=False)
        entry["failed_calls"] += 1
        self._write(data)

    def snapshot(self) -> dict[str, object]:
        """Return today's limits and counters without exposing prompt contents."""
        day = self._today()
        data = self._read()
        daily = data["days"].get(day, {"providers": {}})
        if not isinstance(daily, dict):
            raise UsageBudgetError("Registro diário inválido; orçamento bloqueado.")
        providers = daily.get("providers", {})
        if not isinstance(providers, dict):
            raise UsageBudgetError("Estrutura de provedores inválida; orçamento bloqueado.")

        provider_summary: dict[str, dict[str, int]] = {}
        for name, raw in sorted(providers.items()):
            counters = self._validate_counters(raw, name)
            counters["effective_input_tokens"] = max(
                counters["estimated_input_tokens"],
                counters["reported_input_tokens"],
            )
            counters["effective_output_tokens"] = max(
                counters["reserved_output_tokens"],
                counters["reported_output_tokens"],
            )
            provider_summary[name] = counters

        totals = self._totals(daily)
        return {
            "date_utc": day,
            "limits": asdict(self.limits),
            "totals": totals,
            "providers": provider_summary,
        }

    def _today(self) -> str:
        now = self._clock()
        if not isinstance(now, datetime) or now.tzinfo is None:
            raise UsageBudgetError("O relógio do orçamento precisa ter fuso horário.")
        return now.astimezone(timezone.utc).date().isoformat()

    @staticmethod
    def _valid_usage(value: int | None) -> int:
        if value is None:
            return 0
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise UsageBudgetError("Uso de tokens retornado pelo provedor é inválido.")
        return value

    @staticmethod
    def _validate_counters(raw: object, provider: str) -> dict[str, int]:
        if not isinstance(raw, dict):
            raise UsageBudgetError(f"Registro de uso inválido para {provider}.")
        result: dict[str, int] = {}
        for field in _COUNTER_FIELDS:
            value = raw.get(field, 0)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise UsageBudgetError(
                    f"Contador {field} inválido para {provider}; orçamento bloqueado."
                )
            result[field] = value
        return result

    def _provider_entry(
        self, daily: dict[str, object], provider: str, *, create: bool = True
    ) -> dict[str, int]:
        providers = daily.setdefault("providers", {})
        if not isinstance(providers, dict):
            raise UsageBudgetError("Estrutura de provedores inválida; orçamento bloqueado.")
        if provider not in providers:
            if not create:
                raise UsageBudgetError("Reserva de orçamento não encontrada.")
            providers[provider] = {field: 0 for field in _COUNTER_FIELDS}
        raw = providers[provider]
        self._validate_counters(raw, provider)
        return raw

    @staticmethod
    def _totals(daily: dict[str, object]) -> dict[str, int]:
        providers = daily.get("providers", {})
        if not isinstance(providers, dict):
            raise UsageBudgetError("Estrutura de provedores inválida; orçamento bloqueado.")
        counters = [
            UsageBudget._validate_counters(value, name)
            for name, value in providers.items()
        ]
        totals = {
            field: sum(item[field] for item in counters)
            for field in _COUNTER_FIELDS
        }
        totals["effective_input_tokens"] = max(
            totals["estimated_input_tokens"], totals["reported_input_tokens"]
        )
        totals["effective_output_tokens"] = max(
            totals["reserved_output_tokens"], totals["reported_output_tokens"]
        )
        return totals

    def _read(self) -> dict[str, object]:
        if not self.storage_path.exists():
            return {"version": 1, "days": {}}
        try:
            raw = json.loads(self.storage_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise UsageBudgetError(
                "Arquivo local de orçamento inválido ou inacessível; chamada bloqueada."
            ) from exc
        if (
            not isinstance(raw, dict)
            or raw.get("version") != 1
            or not isinstance(raw.get("days"), dict)
        ):
            raise UsageBudgetError(
                "Formato do orçamento desconhecido; chamada bloqueada para segurança."
            )
        return raw

    def _write(self, data: dict[str, object]) -> None:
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
            ) as handle:
                temporary_path = handle.name
                json.dump(data, handle, ensure_ascii=False, indent=2, sort_keys=True)
                handle.write("\n")
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary_path, self.storage_path)
        except OSError as exc:
            if temporary_path:
                try:
                    os.unlink(temporary_path)
                except OSError:
                    pass
            raise UsageBudgetError(
                "Não foi possível persistir o orçamento local; chamada bloqueada."
            ) from exc
