"""Provider-neutral contracts for future AI model integrations.

This module defines interfaces only. It performs no network calls and reads
no credentials, so importing it cannot create API usage or costs.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable


class ProviderError(RuntimeError):
    """Base error for provider registration and invocation problems."""


class ProviderNotFoundError(ProviderError):
    """Raised when a requested provider name is not registered."""


@dataclass(frozen=True, slots=True)
class GenerationRequest:
    """Validated, provider-independent input for one model generation."""

    system_prompt: str
    user_prompt: str
    max_output_tokens: int = 1024

    def __post_init__(self) -> None:
        if not self.system_prompt.strip():
            raise ValueError("system_prompt não pode ficar vazio.")
        if not self.user_prompt.strip():
            raise ValueError("user_prompt não pode ficar vazio.")
        if isinstance(self.max_output_tokens, bool) or not isinstance(
            self.max_output_tokens, int
        ):
            raise ValueError("max_output_tokens deve ser um número inteiro.")
        if not 1 <= self.max_output_tokens <= 8192:
            raise ValueError("max_output_tokens deve ficar entre 1 e 8192.")


@dataclass(frozen=True, slots=True)
class GenerationResult:
    """Normalized result returned by any provider adapter."""

    provider: str
    model: str
    text: str
    input_tokens: int | None = None
    output_tokens: int | None = None
    response_metadata: dict[str, str | int | None] | None = None

    def __post_init__(self) -> None:
        if not self.provider.strip():
            raise ValueError("provider não pode ficar vazio.")
        if not self.model.strip():
            raise ValueError("model não pode ficar vazio.")
        if not self.text.strip():
            raise ValueError("text não pode ficar vazio.")
        for field_name in ("input_tokens", "output_tokens"):
            value = getattr(self, field_name)
            if value is not None and (
                isinstance(value, bool) or not isinstance(value, int) or value < 0
            ):
                raise ValueError(
                    f"{field_name} deve ser um inteiro não negativo ou None."
                )
        if self.response_metadata is not None:
            if not isinstance(self.response_metadata, dict) or any(
                not isinstance(key, str)
                or value is not None and (
                    isinstance(value, bool) or not isinstance(value, (str, int))
                )
                for key, value in self.response_metadata.items()
            ):
                raise ValueError("response_metadata deve conter somente valores escalares seguros.")


@runtime_checkable
class AIProvider(Protocol):
    """Structural interface every future provider adapter must implement."""

    @property
    def name(self) -> str:
        """Stable provider identifier, for example 'gemini'."""
        ...

    def generate(self, request: GenerationRequest) -> GenerationResult:
        """Generate text and return the normalized result."""
        ...


class ProviderRegistry:
    """Explicit registry; no provider is loaded or called implicitly."""

    def __init__(self) -> None:
        self._providers: dict[str, AIProvider] = {}

    def register(self, provider: AIProvider) -> None:
        name = provider.name.strip().lower()
        if not name:
            raise ProviderError("O provedor precisa informar um nome.")
        if name in self._providers:
            raise ProviderError(f"Provedor já registrado: {name}")
        self._providers[name] = provider

    def get(self, name: str) -> AIProvider:
        key = name.strip().lower()
        try:
            return self._providers[key]
        except KeyError as exc:
            raise ProviderNotFoundError(f"Provedor não registrado: {key}") from exc

    def names(self) -> tuple[str, ...]:
        return tuple(sorted(self._providers))
