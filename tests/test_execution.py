import pytest

from muso.execution import (
    CodeExecutionDisabledError,
    CodeExecutionGate,
    GeneratedCodeArtifact,
)


def test_generated_code_is_stored_as_inert_text():
    artifact = GeneratedCodeArtifact(source="print('hello')", language="python")
    assert artifact.source == "print('hello')"
    assert artifact.language == "python"


def test_artifact_rejects_empty_or_oversized_fields():
    with pytest.raises(ValueError, match="não vazio"):
        GeneratedCodeArtifact(source=" ", language="python")
    with pytest.raises(ValueError, match="não vazio"):
        GeneratedCodeArtifact(source="print(1)", language=" ")
    with pytest.raises(ValueError, match="100000"):
        GeneratedCodeArtifact(source="x" * 100001, language="python")
    with pytest.raises(ValueError, match="40"):
        GeneratedCodeArtifact(source="print(1)", language="x" * 41)


def test_artifact_rejects_non_text_fields():
    with pytest.raises(ValueError, match="source"):
        GeneratedCodeArtifact(source=None, language="python")
    with pytest.raises(ValueError, match="language"):
        GeneratedCodeArtifact(source="print(1)", language=None)


def test_execution_gate_always_denies_without_running_code():
    artifact = GeneratedCodeArtifact(
        source="raise RuntimeError('must never run')", language="python"
    )
    with pytest.raises(CodeExecutionDisabledError, match="desativada"):
        CodeExecutionGate().execute(artifact)


def test_execution_gate_rejects_untyped_input():
    with pytest.raises(TypeError, match="GeneratedCodeArtifact"):
        CodeExecutionGate().execute("print('not an artifact')")
