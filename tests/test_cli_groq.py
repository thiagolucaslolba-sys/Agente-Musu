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


def test_cli_ask_honors_custom_system_prompt(monkeypatch, capsys, tmp_path):
    """O valor passado em --system deve chegar sem alteração ao GenerationRequest."""
    captured = {}

    class FakeGroqProviderCustomSystem:
        name = "groq"

        def generate(self, request):
            captured["system_prompt"] = request.system_prompt
            return GenerationResult(
                provider="groq",
                model="fake-model",
                text="Resposta com sistema personalizado.",
                input_tokens=8,
                output_tokens=4,
            )

    monkeypatch.setenv("MUSO_USAGE_FILE", str(tmp_path / "usage.json"))
    monkeypatch.setattr(
        "muso.cli.GroqProvider.from_environment",
        lambda: FakeGroqProviderCustomSystem(),
    )

    result = main(
        [
            "ask",
            "Oi",
            "--system",
            "Seja conciso e responda em inglês.",
            "--max-output-tokens",
            "64",
        ]
    )

    assert result == 0
    assert captured["system_prompt"] == "Seja conciso e responda em inglês."
    assert capsys.readouterr().out.strip() == "Resposta com sistema personalizado."


def test_cli_ask_dry_run_uses_custom_system_prompt(monkeypatch, capsys, tmp_path):
    """O dry-run deve estimar o orçamento com o system prompt personalizado."""
    usage_file = tmp_path / "usage.json"
    monkeypatch.setenv("MUSO_USAGE_FILE", str(usage_file))
    monkeypatch.setattr(
        "muso.cli.GroqProvider.from_environment",
        lambda: pytest.fail("dry-run não deve inicializar o provedor"),
    )

    huge_system = "x" * 60000
    result = main(["ask", "Oi", "--system", huge_system, "--dry-run"])
    output = capsys.readouterr().out

    assert result == 2
    assert "BLOQUEADO" in output
    assert not usage_file.exists()

    allowed = main(["ask", "Oi", "--dry-run"])
    assert allowed == 0
    assert not usage_file.exists()


def test_cli_ask_rejects_empty_system_prompt(monkeypatch, tmp_path):
    """Um system prompt vazio deve falhar fechado antes de provedor ou orçamento."""
    usage_file = tmp_path / "usage.json"
    monkeypatch.setenv("MUSO_USAGE_FILE", str(usage_file))
    monkeypatch.setattr(
        "muso.cli.GroqProvider.from_environment",
        lambda: pytest.fail("system prompt vazio não deve chegar ao provedor"),
    )

    with pytest.raises(SystemExit) as exc:
        main(["ask", "Oi", "--system", ""])

    assert exc.value.code == 2
    assert not usage_file.exists()
