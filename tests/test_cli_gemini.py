import pytest

from muso.cli import main
from muso.providers import GenerationResult, GeminiProviderError


class FakeGeminiProvider:
    name = "gemini"

    def generate(self, request):
        assert request.system_prompt.startswith("Você é")
        assert request.user_prompt == "Teste sintético Gemini"
        assert request.max_output_tokens == 64
        return GenerationResult(
            provider="gemini",
            model="fake-model",
            text="Gemini simulado respondeu.",
            input_tokens=5,
            output_tokens=3,
        )


def test_cli_ask_can_select_gemini(monkeypatch, capsys, tmp_path):
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "usage.json"))
    monkeypatch.setattr(
        "muso.cli.GeminiProvider.from_environment",
        lambda: FakeGeminiProvider(),
    )

    result = main([
        "ask",
        "Teste",
        "sintético",
        "Gemini",
        "--provider",
        "gemini",
        "--max-output-tokens",
        "64",
    ])

    assert result == 0
    assert capsys.readouterr().out.strip() == "Gemini simulado respondeu."


def test_cli_gemini_fails_closed_when_disabled(monkeypatch, capsys):
    def disabled_provider():
        raise GeminiProviderError("Integração Gemini desativada.")

    monkeypatch.setattr("muso.cli.GeminiProvider.from_environment", disabled_provider)

    with pytest.raises(SystemExit) as exc:
        main(["ask", "Oi", "--provider", "gemini"])

    assert exc.value.code == 2
    assert "Integração Gemini desativada" in capsys.readouterr().err
