"""Opt-in Gemini Interactions API adapter using only the Python standard library.

No request is made at import or construction time. The adapter is disabled by
default and uses stateless requests (store=false) to avoid server-side history.
"""

from __future__ import annotations

import json
import os
import re
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .base import GenerationRequest, GenerationResult, ProviderError

API_URL = "https://generativelanguage.googleapis.com/v1beta/interactions"
DEFAULT_MODEL = "gemini-3.1-flash-lite"
MAX_OUTPUT_TOKENS = 2048
DEFAULT_TIMEOUT_SECONDS = 20


def _safe_error_details(
    exc: HTTPError, api_key: str | None
) -> tuple[str | None, str | None]:
    """Read a bounded JSON error body without exposing credentials."""
    try:
        raw_body = exc.read(4096)
        payload = json.loads(raw_body.decode("utf-8"))
        error = payload.get("error", {}) if isinstance(payload, dict) else {}
        if not isinstance(error, dict):
            return None, None
        message = error.get("message")
        status = error.get("status")
        if isinstance(message, str):
            message = " ".join(message.split())[:400]
            if api_key:
                message = message.replace(api_key, "[REDACTED]")
            message = re.sub(
                r"(?i)\bBearer\s+[^\s,;]+",
                "Bearer [REDACTED]",
                message,
            )
        else:
            message = None
        if not isinstance(status, str):
            status = None
        return message, status
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, AttributeError):
        return None, None


class GeminiProviderError(ProviderError):
    """Raised when Gemini is disabled or a request fails."""


class GeminiProvider:
    """Google Gemini Interactions API adapter with explicit opt-in.

    Enable with MUSO_GEMINI_ENABLED=1 and GEMINI_API_KEY. GOOGLE_API_KEY is
    accepted as a fallback for existing Termux setups.
    """

    name = "gemini"

    def __init__(
        self,
        *,
        enabled: bool = False,
        api_key: str | None = None,
        model: str = DEFAULT_MODEL,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
        transport: Callable[..., Any] | None = None,
    ) -> None:
        self._enabled = enabled is True
        self.model = model.strip()
        if not self.model:
            raise ValueError("O modelo Gemini não pode ficar vazio.")
        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
            raise ValueError("O timeout deve ser numérico.")
        if not 1 <= timeout <= 60:
            raise ValueError("O timeout deve ficar entre 1 e 60 segundos.")
        self.timeout = float(timeout)
        self._transport = transport or urlopen
        self._api_key: str | None = None

        # Do not read credential variables unless the provider is enabled.
        if self._enabled:
            selected_key = (
                api_key
                or os.getenv("GEMINI_API_KEY")
                or os.getenv("GOOGLE_API_KEY")
            )
            if not selected_key or not selected_key.strip():
                raise GeminiProviderError(
                    "Gemini habilitado, mas GEMINI_API_KEY ou GOOGLE_API_KEY não foi configurada."
                )
            self._api_key = selected_key.strip()

    @classmethod
    def from_environment(
        cls,
        *,
        model: str | None = None,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
        transport: Callable[..., Any] | None = None,
    ) -> "GeminiProvider":
        """Create an adapter; requests stay disabled unless explicitly opted in."""
        enabled = os.getenv("MUSO_GEMINI_ENABLED", "").strip() == "1"
        selected_model = model or os.getenv("GEMINI_MODEL", DEFAULT_MODEL)
        return cls(
            enabled=enabled,
            model=selected_model,
            timeout=timeout,
            transport=transport,
        )

    def generate(self, request: GenerationRequest) -> GenerationResult:
        if not self._enabled:
            raise GeminiProviderError(
                "Integração Gemini desativada. Defina MUSO_GEMINI_ENABLED=1 para habilitar."
            )
        if not isinstance(request, GenerationRequest):
            raise TypeError("request deve ser uma GenerationRequest.")
        if request.max_output_tokens > MAX_OUTPUT_TOKENS:
            raise GeminiProviderError(
                f"Limite local: no máximo {MAX_OUTPUT_TOKENS} tokens de saída por chamada."
            )

        payload = {
            "model": self.model,
            "input": request.user_prompt,
            "system_instruction": request.system_prompt,
            "generation_config": {
                "max_output_tokens": request.max_output_tokens,
                "temperature": 0.2,
            },
            "store": False,
        }
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        http_request = Request(
            API_URL,
            data=body,
            headers={
                "x-goog-api-key": self._api_key or "",
                "Content-Type": "application/json",
            },
            method="POST",
        )

        # Deliberately no retry: retries may duplicate API usage.
        try:
            with self._transport(http_request, timeout=self.timeout) as response:
                raw_response = response.read()
        except HTTPError as exc:
            detail, error_status = _safe_error_details(exc, self._api_key)
            suffix = f" Detalhe Gemini: {detail}" if detail else ""
            status_suffix = f" Código: {error_status}." if error_status else ""
            if exc.code == 429:
                raise GeminiProviderError(
                    f"Gemini recusou a chamada por limite de uso (HTTP 429).{status_suffix}{suffix} Nenhuma nova tentativa automática foi feita."
                ) from None
            if exc.code == 401:
                raise GeminiProviderError(
                    f"Gemini não aceitou a credencial (HTTP 401). Confira a chave configurada no Termux.{status_suffix}{suffix}"
                ) from None
            if exc.code == 403:
                raise GeminiProviderError(
                    f"Gemini negou a solicitação (HTTP 403). Confira o acesso do projeto/modelo e o nível da API habilitado.{status_suffix}{suffix}"
                ) from None
            raise GeminiProviderError(
                f"Falha HTTP do Gemini (status {exc.code}).{status_suffix}{suffix} Nenhuma nova tentativa automática foi feita."
            ) from None
        except (TimeoutError, URLError):
            raise GeminiProviderError(
                "Falha de rede ou timeout ao conectar ao Gemini. Nenhuma nova tentativa automática foi feita."
            ) from None
        except OSError:
            raise GeminiProviderError(
                "Não foi possível completar a conexão com o Gemini."
            ) from None

        try:
            data = json.loads(raw_response.decode("utf-8"))
            steps = data["steps"]
            text_parts = [
                item["text"]
                for step in steps
                if isinstance(step, dict) and step.get("type") == "model_output"
                for item in step.get("content", [])
                if isinstance(item, dict)
                and item.get("type") == "text"
                and isinstance(item.get("text"), str)
            ]
            output_text = "\n".join(text_parts).strip()
        except (UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError):
            raise GeminiProviderError(
                "Resposta do Gemini inválida ou incompatível com a Interactions API."
            ) from None

        if not output_text:
            raise GeminiProviderError("O Gemini retornou uma resposta vazia.")

        usage = data.get("usage") or {}
        input_tokens = usage.get("total_input_tokens")
        output_tokens = usage.get("total_output_tokens")
        if not isinstance(input_tokens, int) or isinstance(input_tokens, bool):
            input_tokens = None
        if not isinstance(output_tokens, int) or isinstance(output_tokens, bool):
            output_tokens = None

        return GenerationResult(
            provider=self.name,
            model=str(data.get("model") or self.model),
            text=output_text,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
        )
