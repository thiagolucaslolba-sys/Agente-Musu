import pytest

from muso.providers import (
    GenerationRequest,
    GenerationResult,
    ProviderError,
    ProviderNotFoundError,
    ProviderRegistry,
)


class FakeProvider:
    name = "TestProvider"

    def generate(self, request):
        return GenerationResult(
            provider=self.name,
            model="fake-v1",
            text=f"Resposta: {request.user_prompt}",
            input_tokens=3,
            output_tokens=4,
        )


def test_generation_request_validates_fields():
    request = GenerationRequest("system", "user", 512)
    assert request.max_output_tokens == 512
    with pytest.raises(ValueError, match="system_prompt"):
        GenerationRequest(" ", "user")
    with pytest.raises(ValueError, match="user_prompt"):
        GenerationRequest("system", " ")
    with pytest.raises(ValueError, match="inteiro"):
        GenerationRequest("system", "user", True)
    with pytest.raises(ValueError, match="entre 1 e 8192"):
        GenerationRequest("system", "user", 0)


def test_generation_result_validates_usage_counts():
    result = GenerationResult("test", "fake-v1", "ok", 0, 4)
    assert result.output_tokens == 4
    with pytest.raises(ValueError, match="inteiro não negativo"):
        GenerationResult("test", "fake-v1", "ok", -1, 4)


def test_registry_registers_and_returns_provider():
    registry = ProviderRegistry()
    provider = FakeProvider()
    registry.register(provider)

    assert registry.names() == ("testprovider",)
    assert registry.get("TESTPROVIDER") is provider
    response = registry.get("testprovider").generate(
        GenerationRequest("system", "hello")
    )
    assert response.text == "Resposta: hello"
    assert response.provider == "TestProvider"


def test_registry_rejects_duplicates_and_unknown_names():
    registry = ProviderRegistry()
    registry.register(FakeProvider())
    with pytest.raises(ProviderError, match="já registrado"):
        registry.register(FakeProvider())
    with pytest.raises(ProviderNotFoundError, match="não registrado"):
        registry.get("gemini")
