"""Opt-in Groq Chat Completions adapter using only the Python standard library.

No network call is made at import or construction time. Calls require explicit
enablement and a key supplied through the environment or constructor.
"""

from __future__ import annotations

import json
import os
import re
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .base import GenerationRequest, GenerationResult, ProviderError

API_URL = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_MODEL = "openai/gpt-oss-20b"
MAX_OUTPUT_TOKENS = 2048
DEFAULT_TIMEOUT_SECONDS = 20
USER_AGENT = "Agente-Muso/1.0"


def _safe_error_details(exc: HTTPError, api_key: str | None) -> tuple[str | None, str | None]:
    """Read a bounded API error body (JSON or plain text) without exposing credentials."""
    try:
        raw_body = exc.read(4096)
        decoded = raw_body.decode("utf-8", errors="replace").strip()
        if not decoded:
            return None, None

        try:
            payload = json.loads(decoded)
        except json.JSONDecodeError:
            payload = None

        message: str | None = None
        code: str | None = None
        if isinstance(payload, dict):
            error = payload.get("error", payload)
            if isinstance(error, dict):
                candidate_message = (
                    error.get("message")
                    or error.get("detail")
                    or error.get("error_description")
                    or payload.get("message")
                )
                candidate_code = error.get("code") or payload.get("code")
                if isinstance(candidate_message, str):
                    message = candidate_message
                if isinstance(candidate_code, str):
                    code = candidate_code
        if message is None:
            message = decoded

        message = " ".join(message.split())[:400]
        if api_key:
            message = message.replace(api_key, "[REDACTED]")
        message = re.sub(
            r"(?i)\bBearer\s+[^\s,;]+",
            "Bearer [REDACTED]",
            message,
        )
        message = re.sub(
            r"(?i)\bgsk_[A-Za-z0-9_-]{8,}\b",
            "[REDACTED]",
            message,
        )
        return message or None, code
    except (OSError, UnicodeDecodeError, AttributeError):
        return None, None


class GroqProviderError(ProviderError):
    """Raised when the Groq adapter is disabled or a request fails."""


class GroqProvider:
    """Groq adapter with safe defaults and no automatic retries.

    The adapter is disabled by default. To opt in, construct it with
    enabled=True and provide api_key or GROQ_API_KEY.
    from_environment opts in only when MUSO_GROQ_ENABLED=1.

    A custom transport can be injected in tests; it must accept a
    urllib Request and timeout keyword and return a context-manager response.
    """

    name = "groq"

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
            raise ValueError("O modelo Groq não pode ficar vazio.")
        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
            raise ValueError("O timeout deve ser numérico.")
        if not 1 <= timeout <= 60:
            raise ValueError("O timeout deve ficar entre 1 e 60 segundos.")
        self.timeout = float(timeout)
        self._transport = transport or urlopen
        self._api_key: str | None = None

        # Do not even read the API-key environment variable when disabled.
        if self._enabled:
            selected_key = api_key or os.getenv("GROQ_API_KEY")
            if not selected_key or not selected_key.strip():
                raise GroqProviderError(
                    "Groq habilitado, mas GROQ_API_KEY não foi configurada."
                )
            self._api_key = selected_key.strip()

    @classmethod
    def from_environment(
        cls,
        *,
        model: str | None = None,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
        transport: Callable[..., Any] | None = None,
    ) -> "GroqProvider":
        """Create an adapter; real requests stay disabled unless explicitly opted in."""
        enabled = os.getenv("MUSO_GROQ_ENABLED", "").strip() == "1"
        selected_model = model or os.getenv("GROQ_MODEL", DEFAULT_MODEL)
        return cls(
            enabled=enabled,
            model=selected_model,
            timeout=timeout,
            transport=transport,
        )

    def generate(self, request: GenerationRequest) -> GenerationResult:
        if not self._enabled:
            raise GroqProviderError(
                "Integração Groq desativada. Defina MUSO_GROQ_ENABLED=1 para habilitar."
            )
        if not isinstance(request, GenerationRequest):
            raise TypeError("request deve ser uma GenerationRequest.")
        if request.max_output_tokens > MAX_OUTPUT_TOKENS:
            raise GroqProviderError(
                f"Limite local: no máximo {MAX_OUTPUT_TOKENS} tokens de saída por chamada."
            )

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": request.system_prompt},
                {"role": "user", "content": request.user_prompt},
            ],
            "max_completion_tokens": request.max_output_tokens,
            "temperature": 0.2,
            "stream": False,
        }
        # GPT-OSS is a reasoning model. A low effort leaves more of the
        # bounded completion budget available for the requested final answer.
        if self.model in {"openai/gpt-oss-20b", "openai/gpt-oss-120b"}:
            payload["reasoning_effort"] = "low"
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        http_request = Request(
            API_URL,
            data=body,
            headers={
                "Authorization": f"Bearer {self._api_key}",
                "Content-Type": "application/json",
                "User-Agent": USER_AGENT,
            },
            method="POST",
        )

        # Deliberately no retry: retrying can duplicate API usage.
        http_status: int | None = None
        content_type: str | None = None
        try:
            with self._transport(http_request, timeout=self.timeout) as response:
                status = getattr(response, "status", None)
                if status is None:
                    getcode = getattr(response, "getcode", None)
                    status = getcode() if callable(getcode) else None
                if isinstance(status, int) and not isinstance(status, bool):
                    http_status = status
                headers = getattr(response, "headers", None)
                if headers is not None and hasattr(headers, "get"):
                    header_value = headers.get("Content-Type")
                    if isinstance(header_value, str):
                        content_type = header_value[:100]
                raw_response = response.read()
        except HTTPError as exc:
            detail, error_code = _safe_error_details(exc, self._api_key)
            suffix = f" Detalhe Groq: {detail}" if detail else ""
            code_suffix = f" Código: {error_code}." if error_code else ""
            if exc.code == 429:
                raise GroqProviderError(
                    f"Groq recusou a chamada por limite de uso (HTTP 429).{code_suffix}{suffix} Nenhuma nova tentativa automática foi feita."
                ) from None
            if exc.code == 401:
                raise GroqProviderError(
                    f"Groq não aceitou as credenciais (HTTP 401). Confira se GROQ_API_KEY está completa, ativa e pertence ao projeto esperado.{code_suffix}{suffix}"
                ) from None
            if exc.code == 403:
                if error_code == "model_permission_blocked_org":
                    hint = "O modelo está bloqueado nas permissões da organização. Confira https://console.groq.com/settings/limits."
                elif error_code == "model_permission_blocked_project":
                    hint = "O modelo está bloqueado nas permissões do projeto selecionado. Confira https://console.groq.com/settings/project/limits."
                elif error_code == "model_terms_required":
                    hint = "O projeto precisa aceitar os termos exigidos para este modelo no Console Groq."
                else:
                    hint = "HTTP 403 indica restrição de permissão; verifique organização, projeto, chave e permissões do modelo."
                raise GroqProviderError(
                    f"Groq negou a solicitação (HTTP 403). {hint}{code_suffix}{suffix}"
                ) from None
            raise GroqProviderError(
                f"Falha HTTP do Groq (status {exc.code}).{code_suffix}{suffix} Nenhuma nova tentativa automática foi feita."
            ) from None
        except TimeoutError:
            raise GroqProviderError(
                "Timeout ao aguardar resposta do Groq; nenhuma resposta HTTP foi recebida. Nenhuma nova tentativa automática foi feita."
            ) from None
        except URLError as exc:
            if isinstance(getattr(exc, "reason", None), TimeoutError):
                raise GroqProviderError(
                    "Timeout de rede ao aguardar o Groq; nenhuma resposta HTTP foi recebida. Nenhuma nova tentativa automática foi feita."
                ) from None
            raise GroqProviderError(
                "Falha de rede ao conectar ao Groq; nenhuma resposta HTTP foi recebida. Nenhuma nova tentativa automática foi feita."
            ) from None
        except OSError:
            raise GroqProviderError(
                "Falha de transporte ao conectar ao Groq; status HTTP indisponível."
            ) from None

        status_label = f"HTTP {http_status}" if http_status is not None else "status HTTP indisponível"
        if not raw_response:
            raise GroqProviderError(
                f"Groq retornou corpo HTTP vazio ({status_label}; model={self.model})."
            )

        try:
            data = json.loads(raw_response.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise GroqProviderError(
                f"Resposta do Groq não é JSON UTF-8 válido ({status_label}; bytes={len(raw_response)}; content_type={content_type or 'indisponível'})."
            ) from None
        if not isinstance(data, dict):
            raise GroqProviderError(
                f"Resposta JSON do Groq tem estrutura inválida ({status_label}; raiz não é objeto)."
            )
        choices = data.get("choices")
        if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
            raise GroqProviderError(
                f"Resposta JSON do Groq sem choices válidas ({status_label}; model={self.model})."
            )
        choice = choices[0]
        message = choice.get("message")
        if not isinstance(message, dict):
            raise GroqProviderError(
                f"Resposta JSON do Groq sem message válida ({status_label}; model={self.model})."
            )
        text = message.get("content")

        if not isinstance(text, str) or not text.strip():
            if "content" not in message:
                content_state = "missing"
            elif text is None:
                content_state = "null"
            elif isinstance(text, str):
                content_state = "blank"
            else:
                content_state = f"type-{type(text).__name__}"
            usage_data = data.get("usage") if isinstance(data.get("usage"), dict) else {}
            completion_details = usage_data.get("completion_tokens_details")
            if not isinstance(completion_details, dict):
                completion_details = {}
            reasoning = message.get("reasoning")
            tool_calls = message.get("tool_calls")
            refusal = message.get("refusal")
            finish_reason = choice.get("finish_reason")
            completion_tokens = usage_data.get("completion_tokens")
            reasoning_tokens = completion_details.get("reasoning_tokens")
            model_name = data.get("model") or self.model
            diagnostics = (
                f"{status_label}; model={str(model_name)[:100]}; "
                f"content_state={content_state}; finish_reason={str(finish_reason)[:40]}; "
                f"completion_tokens={completion_tokens if isinstance(completion_tokens, int) and not isinstance(completion_tokens, bool) else 'indisponível'}; "
                f"reasoning_tokens={reasoning_tokens if isinstance(reasoning_tokens, int) and not isinstance(reasoning_tokens, bool) else 'indisponível'}; "
                f"reasoning_chars={len(reasoning) if isinstance(reasoning, str) else 0}; "
                f"refusal={bool(refusal)}; "
                f"tool_calls={len(tool_calls) if isinstance(tool_calls, list) else 0}"
            )
            raise GroqProviderError(
                f"Groq retornou message.content vazio ({diagnostics})."
            )

        usage = data.get("usage") or {}
        input_tokens = usage.get("prompt_tokens")
        output_tokens = usage.get("completion_tokens")
        if not isinstance(input_tokens, int) or isinstance(input_tokens, bool):
            input_tokens = None
        if not isinstance(output_tokens, int) or isinstance(output_tokens, bool):
            output_tokens = None

        response_model = str(data.get("model") or self.model)[:100]
        finish_reason = choice.get("finish_reason")
        response_metadata = {
            "http_status": http_status,
            "content_type": content_type[:100] if content_type else None,
            "model": response_model,
            "finish_reason": str(finish_reason)[:40] if finish_reason is not None else None,
            "prompt_tokens": input_tokens,
            "completion_tokens": output_tokens,
        }
        return GenerationResult(
            provider=self.name,
            model=response_model,
            text=text.strip(),
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            response_metadata=response_metadata,
        )
