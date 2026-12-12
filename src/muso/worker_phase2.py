"""Fail-closed budget preflight for the future Phase 2 worker.

This module reserves usage against an existing local ledger. It does not
construct a provider, read credentials, or perform network requests.
"""
from __future__ import annotations

from .budget import UsageBudget, UsageBudgetError, UsageReservation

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
