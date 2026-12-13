import io
import json
from urllib.error import HTTPError

import pytest

from muso.providers import GenerationRequest
from muso.providers.groq import (
    API_URL,
    DEFAULT_MODEL,
    GroqProvider,
    GroqProviderError,
    USER_AGENT,
)


class FakeResponse:
    def __init__(self, payload, *, status=200, content_type="application/json"):
        self.payload = json.dumps(payload).encode("utf-8")
        self.status = status
        self.headers = {"Content-Type": content_type}

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        return self.payload


def completion_payload(text="resposta simulada"):
    return {
        "model": DEFAULT_MODEL,
        "choices": [{"message": {"role": "assistant", "content": text}}],
        "usage": {"prompt_tokens": 12, "completion_tokens": 7},
    }


def test_provider_is_disabled_by_default_even_with_api_key(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "must-not-be-used")
    monkeypatch.delenv("MUSO_GROQ_ENABLED", raising=False)
    provider = GroqProvider.from_environment()

    with pytest.raises(GroqProviderError, match="desativada"):
        provider.generate(GenerationRequest("system", "user"))


def test_enabled_provider_requires_api_key(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    with pytest.raises(GroqProviderError, match="GROQ_API_KEY"):
        GroqProvider(enabled=True)


def test_successful_request_uses_expected_endpoint_headers_and_caps():
    calls = []

    def fake_transport(request, *, timeout):
        calls.append((request, timeout))
        return FakeResponse(completion_payload())

    provider = GroqProvider(
        enabled=True,
        api_key="test-secret",
        transport=fake_transport,
        timeout=11,
    )
    result = provider.generate(GenerationRequest("You are helpful.", "hello", 256))

    request, timeout = calls[0]
    payload = json.loads(request.data.decode("utf-8"))
    assert request.full_url == API_URL
    assert request.get_header("Authorization") == "Bearer test-secret"
    assert request.get_header("User-agent") == USER_AGENT == "Agente-Muso/1.0"
    assert payload["model"] == DEFAULT_MODEL
    assert payload["max_completion_tokens"] == 256
    assert payload["stream"] is False
    assert timeout == 11
    assert result.text == "resposta simulada"
    assert result.provider == "groq"
    assert result.input_tokens == 12
    assert result.output_tokens == 7
    assert "test-secret" not in repr(result)


def test_provider_never_retries_a_rate_limit_error():
    calls = []

    def fail_with_429(_request, *, timeout):
        calls.append(timeout)
        raise HTTPError(API_URL, 429, "Too Many Requests", {}, io.BytesIO(b"private"))

    provider = GroqProvider(
        enabled=True,
        api_key="test-secret",
        transport=fail_with_429,
    )
    with pytest.raises(GroqProviderError, match="HTTP 429"):
        provider.generate(GenerationRequest("system", "user"))
    assert len(calls) == 1


def test_output_token_limit_is_enforced_before_network():
    calls = []

    def fake_transport(_request, *, timeout):
        calls.append(timeout)
        return FakeResponse(completion_payload())

    provider = GroqProvider(
        enabled=True,
        api_key="test-secret",
        transport=fake_transport,
    )
    with pytest.raises(GroqProviderError, match="no máximo 2048"):
        provider.generate(GenerationRequest("system", "user", 2049))
    assert calls == []


def test_invalid_provider_response_is_rejected():
    provider = GroqProvider(
        enabled=True,
        api_key="test-secret",
        transport=lambda *_args, **_kwargs: FakeResponse({"choices": []}),
    )
    with pytest.raises(GroqProviderError, match="sem choices válidas"):
        provider.generate(GenerationRequest("system", "user"))


def test_empty_provider_response_is_rejected():
    provider = GroqProvider(
        enabled=True,
        api_key="test-secret",
        transport=lambda *_args, **_kwargs: FakeResponse(completion_payload("  ")),
    )
    with pytest.raises(GroqProviderError, match="message.content vazio"):
        provider.generate(GenerationRequest("system", "user"))


def test_provider_configuration_is_validated():
    with pytest.raises(ValueError, match="timeout"):
        GroqProvider(timeout=0)
    with pytest.raises(ValueError, match="modelo"):
        GroqProvider(model="  ")


def test_403_reports_model_permission_code_and_settings_url():
    error_body = json.dumps(
        {
            "error": {
                "message": "The model openai/gpt-oss-20b is blocked at the project level.",
                "type": "permissions_error",
                "code": "model_permission_blocked_project",
            }
        }
    ).encode("utf-8")

    def fail_with_403(_request, *, timeout):
        raise HTTPError(API_URL, 403, "Forbidden", {}, io.BytesIO(error_body))

    provider = GroqProvider(
        enabled=True,
        api_key="test-secret",
        transport=fail_with_403,
    )
    with pytest.raises(GroqProviderError) as caught:
        provider.generate(GenerationRequest("system", "user"))

    message = str(caught.value)
    assert "model_permission_blocked_project" in message
    assert "settings/project/limits" in message
    assert "openai/gpt-oss-20b" in message


def test_error_detail_never_echoes_api_key():
    secret = "gsk_test_do_not_echo"
    error_body = json.dumps(
        {
            "error": {
                "message": f"Rejected token {secret}",
                "type": "permissions_error",
                "code": "permission_denied",
            }
        }
    ).encode("utf-8")

    def fail_with_403(_request, *, timeout):
        raise HTTPError(API_URL, 403, "Forbidden", {}, io.BytesIO(error_body))

    provider = GroqProvider(
        enabled=True,
        api_key=secret,
        transport=fail_with_403,
    )
    with pytest.raises(GroqProviderError) as caught:
        provider.generate(GenerationRequest("system", "user"))

    assert secret not in str(caught.value)
    assert "[REDACTED]" in str(caught.value)


def test_plain_text_error_body_is_reported_without_exposing_api_key():
    secret = "gsk_test_sensitive_key_123456"
    error_body = f"Access denied by project policy for {secret}".encode("utf-8")

    def fail_with_403(_request, *, timeout):
        raise HTTPError(API_URL, 403, "Forbidden", {}, io.BytesIO(error_body))

    provider = GroqProvider(
        enabled=True,
        api_key=secret,
        transport=fail_with_403,
    )
    with pytest.raises(GroqProviderError) as caught:
        provider.generate(GenerationRequest("system", "user"))

    message = str(caught.value)
    assert "project policy" in message
    assert secret not in message
    assert "[REDACTED]" in message


def test_bearer_token_in_json_error_body_is_redacted():
    error_body = json.dumps(
        {"error": {"message": "Access denied: Bearer unrelated-sensitive-token"}}
    ).encode("utf-8")

    def fail_with_403(_request, *, timeout):
        raise HTTPError(API_URL, 403, "Forbidden", {}, io.BytesIO(error_body))

    provider = GroqProvider(
        enabled=True,
        api_key="test-secret",
        transport=fail_with_403,
    )
    with pytest.raises(GroqProviderError) as caught:
        provider.generate(GenerationRequest("system", "user"))

    assert "Bearer [REDACTED]" in str(caught.value)
    assert "unrelated-sensitive-token" not in str(caught.value)


def test_gpt_oss_requests_low_reasoning_effort_within_bounded_budget():
    captured = {}

    def fake_transport(request, *, timeout):
        captured.update(json.loads(request.data.decode("utf-8")))
        return FakeResponse(completion_payload())

    provider = GroqProvider(enabled=True, api_key="test-secret", transport=fake_transport)
    provider.generate(GenerationRequest("system", "user", 512))

    assert captured["model"] == "openai/gpt-oss-20b"
    assert captured["reasoning_effort"] == "low"
    assert captured["max_completion_tokens"] == 512


def test_empty_content_reports_success_http_status_and_completion_metadata():
    payload = completion_payload("")
    payload["choices"][0]["finish_reason"] = "length"
    payload["choices"][0]["message"]["reasoning"] = "raciocínio sintético"
    payload["usage"]["completion_tokens"] = 512
    payload["usage"]["completion_tokens_details"] = {"reasoning_tokens": 500}

    provider = GroqProvider(
        enabled=True,
        api_key="test-secret",
        transport=lambda *_args, **_kwargs: FakeResponse(payload, status=200),
    )
    with pytest.raises(GroqProviderError) as caught:
        provider.generate(GenerationRequest("system", "user", 512))

    message = str(caught.value)
    assert "HTTP 200" in message
    assert "message.content vazio" in message
    assert "content_state=blank" in message
    assert "finish_reason=length" in message
    assert "completion_tokens=512" in message
    assert "reasoning_tokens=500" in message
    assert "reasoning_chars=" in message


def test_empty_http_body_is_distinct_from_empty_message_content():
    provider = GroqProvider(
        enabled=True,
        api_key="test-secret",
        transport=lambda *_args, **_kwargs: EmptyResponse(),
    )
    with pytest.raises(GroqProviderError, match="corpo HTTP vazio.*HTTP 204"):
        provider.generate(GenerationRequest("system", "user"))


def test_timeout_is_not_reported_as_empty_content_or_authentication():
    def timeout_transport(*_args, **_kwargs):
        raise TimeoutError("synthetic timeout")

    provider = GroqProvider(enabled=True, api_key="test-secret", transport=timeout_transport)
    with pytest.raises(GroqProviderError, match="Timeout.*nenhuma resposta HTTP"):
        provider.generate(GenerationRequest("system", "user"))


def test_authentication_error_remains_distinct_and_includes_real_http_status():
    def unauthorized(_request, *, timeout):
        raise HTTPError(API_URL, 401, "Unauthorized", {}, io.BytesIO(b'{"error":{"message":"invalid key"}}'))

    provider = GroqProvider(enabled=True, api_key="test-secret", transport=unauthorized)
    with pytest.raises(GroqProviderError, match="não aceitou as credenciais.*HTTP 401"):
        provider.generate(GenerationRequest("system", "user"))


def test_invalid_json_reports_http_status_and_content_type():
    class InvalidJsonResponse(FakeResponse):
        def __init__(self):
            self.payload = b"not-json"
            self.status = 200
            self.headers = {"Content-Type": "application/json"}

    provider = GroqProvider(
        enabled=True,
        api_key="test-secret",
        transport=lambda *_args, **_kwargs: InvalidJsonResponse(),
    )
    with pytest.raises(GroqProviderError, match="não é JSON UTF-8 válido.*HTTP 200"):
        provider.generate(GenerationRequest("system", "user"))


class EmptyResponse(FakeResponse):
    def __init__(self):
        self.payload = b""
        self.status = 204
        self.headers = {"Content-Type": "application/json"}


def test_successful_result_preserves_sanitized_http_response_metadata():
    payload = completion_payload("{\\\"files\\\": []}")
    payload["choices"][0]["finish_reason"] = "stop"
    payload["usage"]["prompt_tokens"] = 17
    payload["usage"]["completion_tokens"] = 29
    provider = GroqProvider(
        enabled=True,
        api_key="test-secret",
        transport=lambda *_args, **_kwargs: FakeResponse(payload, status=200),
    )
    result = provider.generate(GenerationRequest("system", "user", 512))
    assert result.response_metadata == {
        "http_status": 200,
        "content_type": "application/json",
        "model": "openai/gpt-oss-20b",
        "finish_reason": "stop",
        "prompt_tokens": 17,
        "completion_tokens": 29,
    }
