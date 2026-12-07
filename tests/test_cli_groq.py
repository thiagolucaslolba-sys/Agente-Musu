import pytest

from muso.cli import main
from muso.providers import GenerationResult, GroqProviderError


class FakeGroqProvider:
    name = "groq"

    def generate(self, request):
        assert request.system_prompt.startswith("Você é")
        assert request.user_prompt == "Responda apenas conexão confirmada"
        assert request.max_output_tokens == 64
        return GenerationResult(
            provider="groq",
            model="fake-model",
            text="Conexão simulada confirmada.",
            input_tokens=8,
            output_tokens=4,
        )


def test_cli_ask_uses_provider_and_prints_result(monkeypatch, capsys, tmp_path):
    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "usage.json"))
    monkeypatch.setattr(
        "muso.cli.GroqProvider.from_environment",
        lambda: FakeGroqProvider(),
    )

    result = main([
        "ask",
        "Responda",
        "apenas",
        "conexão confirmada",
        "--max-output-tokens",
        "64",
    ])

    assert result == 0
    assert capsys.readouterr().out.strip() == "Conexão simulada confirmada."


def test_cli_ask_fails_closed_when_provider_is_disabled(monkeypatch, capsys):
    def disabled_provider():
        raise GroqProviderError("Integração Groq desativada.")

    monkeypatch.setattr("muso.cli.GroqProvider.from_environment", disabled_provider)

    with pytest.raises(SystemExit) as exc:
        main(["ask", "Oi"])

    assert exc.value.code == 2
    assert "Integração Groq desativada" in capsys.readouterr().err
