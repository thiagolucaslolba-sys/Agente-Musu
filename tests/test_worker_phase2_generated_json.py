import json

import pytest

from muso.worker_phase2 import parse_generated_json, sanitized_failed_bytes_hex


RECORDS = '[\\n {\\n "id": "sample-001",\\n "category": "demo",\\n "value": 42\\n },\\n {\\n "id": "sample-002",\\n "category": "demo",\\n "value": 7\\n },\\n {\\n "id": "sample-003",\\n "category": "demo",\\n "value": 99\\n }\\n]'


def test_recovers_literal_escaped_whitespace_outside_json_strings():
    records = parse_generated_json(RECORDS)
    assert [item["id"] for item in records] == [
        "sample-001", "sample-002", "sample-003"
    ]


def test_strips_bom_whitespace_and_markdown_json_fence():
    fenced = "  \ufeff  \n" + chr(96) * 3 + 'json\n[{"id":"sample-001"}]\n' + chr(96) * 3 + "  "
    records = parse_generated_json(fenced)
    assert records == [{"id": "sample-001"}]


def test_recovers_one_layer_of_double_encoded_json():
    encoded = json.dumps('[{"id":"sample-001"}]')
    assert parse_generated_json(encoded) == [{"id": "sample-001"}]


def test_does_not_unescape_sequences_inside_json_string_values():
    value = r'[{"id":"sample-001","note":"literal \\n sequence"}]'
    parsed = parse_generated_json(value)
    assert parsed[0]["note"] == r"literal \n sequence"


def test_failed_bytes_are_exact_after_prompt_and_secret_redaction():
    raw = '["safe", "GROQ_SECRET_VALUE", "PRIVATE_PROMPT"]'
    length, hex_value = sanitized_failed_bytes_hex(
        raw, "GROQ_SECRET_VALUE", "PRIVATE_PROMPT"
    )
    sanitized = '["safe", "[REDACTED]", "[REDACTED]"]'.encode("utf-8")
    assert length == len(sanitized)
    assert hex_value == sanitized.hex()
    assert "PRIVATE_PROMPT".encode().hex() not in hex_value
    assert "GROQ_SECRET_VALUE".encode().hex() not in hex_value


def test_invalid_generated_json_still_fails_strictly():
    with pytest.raises(json.JSONDecodeError):
        parse_generated_json('[\\n not-json]')


def test_recovers_escaped_whitespace_after_double_encoding():
    assert parse_generated_json(json.dumps(RECORDS)) == parse_generated_json(RECORDS)
