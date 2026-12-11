"""Inert code artifacts and a deny-by-default execution boundary.

This module deliberately contains no process, shell, network, or filesystem runner.
Generated code is data only until a separately reviewed sandbox is designed.
"""
from __future__ import annotations

from dataclasses import dataclass


class CodeExecutionDisabledError(PermissionError):
    """Raised whenever execution is requested while the boundary is closed."""


@dataclass(frozen=True, slots=True)
class GeneratedCodeArtifact:
    """A model-produced code sample represented strictly as inert text."""

    source: str
    language: str

    def __post_init__(self) -> None:
        if not isinstance(self.source, str) or not self.source.strip():
            raise ValueError("source deve ser texto não vazio.")
        if len(self.source) > 100_000:
            raise ValueError("source excede 100000 caracteres.")
        if not isinstance(self.language, str) or not self.language.strip():
            raise ValueError("language deve ser texto não vazio.")
        if len(self.language) > 40:
            raise ValueError("language excede 40 caracteres.")


class CodeExecutionGate:
    """Permanent deny-by-default gate; no execution backend is provided."""

    def execute(self, artifact: GeneratedCodeArtifact) -> None:
        if not isinstance(artifact, GeneratedCodeArtifact):
            raise TypeError("artifact deve ser GeneratedCodeArtifact.")
        raise CodeExecutionDisabledError(
            "Execução de código gerado está desativada; nenhum executor foi configurado."
        )
