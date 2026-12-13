"""Offline regression tests for Phase 2 generated-test AST validation."""
import pytest

from scripts.worker_phase2_task091 import validate_test_source


def test_validate_test_source_accepts_only_the_documented_safe_calls():
    source = '''
import json
from pathlib import Path

def test_records():
    records = json.loads(Path("records.json").read_text(encoding="utf-8"))
    assert len(records) == 3
    assert set(records[0]) == {"id", "category", "value"}
    assert isinstance(records[0]["value"], int)
'''
    validate_test_source(source)


def test_rejected_call_reports_callable_and_exact_allowlist_without_arguments():
    source = '''
import pytest

def test_records():
    pytest.raises(AssertionError, match="private marker")
'''
    with pytest.raises(RuntimeError) as caught:
        validate_test_source(source)
    message = str(caught.value)
    assert "generated test call blocked: raises" in message
    assert "allowed_calls=[Path,isinstance,len,loads,read_text,resolve,set,sorted]" in message
    assert "private marker" not in message



def test_invalid_syntax_reports_line_column_and_redacted_single_line_snippet():
    secret = "gsk_synthetic_syntax_secret_123456789"
    source = (
        "def test_records():\\n"
        + "    assert \"private prompt text\" == )  # " + secret + "\\n"
    )
    with pytest.raises(RuntimeError) as caught:
        validate_test_source(source, secrets=(secret, "private prompt text"))
    message = str(caught.value)
    assert "generated pytest syntax invalid" in message
    assert "line=2" in message
    assert "column=" in message
    assert "snippet=" in message
    assert "[REDACTED]" in message
    assert secret not in message
    assert "private prompt text" not in message


def test_prompt_requires_minimal_valid_pytest_assert_structure():
    from scripts.worker_phase2_task091 import TASK_PROMPT

    assert "Use exactly this simple structure" in TASK_PROMPT
    assert "Keep each assert on one physical line" in TASK_PROMPT
    assert "Allowed call names are ONLY" in TASK_PROMPT
    assert "Do not use decorators, fixtures, parametrization" in TASK_PROMPT
