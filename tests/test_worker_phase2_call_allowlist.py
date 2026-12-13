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
