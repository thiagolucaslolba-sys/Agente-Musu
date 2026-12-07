"""Provider-neutral interfaces; concrete integrations are added separately."""

from .base import (
    AIProvider,
    GenerationRequest,
    GenerationResult,
    ProviderError,
    ProviderNotFoundError,
    ProviderRegistry,
)

__all__ = [
    "AIProvider",
    "GenerationRequest",
    "GenerationResult",
    "ProviderError",
    "ProviderNotFoundError",
    "ProviderRegistry",
]
