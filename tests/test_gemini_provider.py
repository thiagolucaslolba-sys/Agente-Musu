import io
import json
from urllib.error import HTTPError

import pytest

from muso.providers import GenerationRequest, GeminiProvider, GeminiProviderError


API_URL = "https://generativelanguage.googleapis.com/v1beta/interactions"


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        return json.dumps(self.payload).encode("utf-8")


def interaction_payload(text="Resposta simulada do Gemini."):
    return {
        "model": "gemini-3.1-flash-lite",
        "steps": [
            {
                "type": "model_output",
                "content": [{"type": "text", "text": text}],
            }
        ],
        "usage": {
            "total_input_tokens": 12,
            "total_output_tokens": 7,
        },
    }


def test_provider_is_disabled_by_default(monkeypatch):
    monkeypatch.delenv("MUSO_GEMINI_ENABLED", raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "test-secret")
    provider = GeminiProvider.from_environment()

    with pytest.raises(GeminiProviderError, match="desativada"):
        provider.generate(GenerationRequest("system", "user"))


def test_provider_uses_stateless_interactions_request_and_normalizes_response():
    captured = {}

    def fake_transport(request, *, timeout):
        captured["url"] = request.full_url
        captured["headers"] = {
            key.lower(): value for key, value in request.header_items()
        }
        captured["payload"] = json.loads(request.data.decode("utf-8"))
        captured["timeout"] = timeout
        return FakeResponse(interaction_payload())

    provider = GeminiProvider(
        enabled=True,
        api_key="test-secret",
        transport=fake_transport,
    )
    result = provider.generate(
        GenerationRequest("Instrução do sistema", "pergunta sintética", 64)
    )

    assert captured["url"] == API_URL
    assert captured["headers"]["x-goog-api-key"] == "test-secret"
    assert captured["payload"]["model"] == "gemini-3.1-flash-lite"
    assert captured["payload"]["system_instruction"] == "Instrução do sistema"
    assert captured["payload"]["input"] == "pergunta sintética"
    assert captured["payload"]["generation_config"]["max_output_tokens"] == 64
    assert captured["payload"]["store"] is False
    assert captured["timeout"] == 20.0
    assert result.provider == "gemini"
    assert result.model == "gemini-3.1-flash-lite"
    assert result.text == "Resposta simulada do Gemini."
    assert result.input_tokens == 12
    assert result.output_tokens == 7


def test_provider_accepts_existing_google_api_key_environment(monkeypatch):
    monkeypatch.setenv("MUSO_GEMINI_ENABLED", "1")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("GOOGLE_API_KEY", "google-key")
    provider = GeminiProvider.from_environment(
        transport=lambda *_args, **_kwargs: FakeResponse(interaction_payload())
    )
    assert provider.name == "gemini"


def test_provider_never_retries_rate_limit_error():
    calls = []

    def fail_with_429(_request, *, timeout):
        calls.append(timeout)
        raise HTTPError(API_URL, 429, "Too Many Requests", {}, io.BytesIO(b"{}"))

    provider = GeminiProvider(
        enabled=True,
        api_key="test-secret",
        transport=fail_with_429,
    )
    with pytest.raises(GeminiProviderError, match="HTTP 429"):
        provider.generate(GenerationRequest("system", "user"))
    assert len(calls) == 1


def test_output_token_limit_is_enforced_before_network():
    calls = []

    provider = GeminiProvider(
        enabled=True,
        api_key="test-secret",
        transport=lambda *_args, **_kwargs: calls.append(True),
    )
    with pytest.raises(GeminiProviderError, match="no máximo 2048"):
        provider.generate(GenerationRequest("system", "user", 2049))
    assert calls == []


def test_invalid_provider_response_is_rejected():
    provider = GeminiProvider(
        enabled=True,
        api_key="test-secret",
        transport=lambda *_args, **_kwargs: FakeResponse({"steps": []}),
    )
    with pytest.raises(GeminiProviderError, match="resposta vazia"):
        provider.generate(GenerationRequest("system", "user"))


def test_error_details_never_echo_api_key():
    secret = "gemini_test_secret"
    error_body = json.dumps(
        {"error": {"message": f"Rejected {secret}", "status": "PERMISSION_DENIED"}}
    ).encode("utf-8")

    def fail_with_403(_request, *, timeout):
        raise HTTPError(API_URL, 403, "Forbidden", {}, io.BytesIO(error_body))

    provider = GeminiProvider(
        enabled=True,
        api_key=secret,
        transport=fail_with_403,
    )
    with pytest.raises(GeminiProviderError) as caught:
        provider.generate(GenerationRequest("system", "user"))

    assert secret not in str(caught.value)
    assert "[REDACTED]" in str(caught.value)
    assert "PERMISSION_DENIED" in str(caught.value)


def test_provider_configuration_is_validated():
    with pytest.raises(ValueError, match="timeout"):
        GeminiProvider(timeout=0)
    with pytest.raises(ValueError, match="modelo"):
        GeminiProvider(model="  ")
