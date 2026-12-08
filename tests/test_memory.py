from pathlib import Path
import re


MEMORY_PATH = Path(__file__).resolve().parents[1] / "CENTRAL" / "MEMORY.md"
REQUIRED_FIELDS = (
    "Data (UTC):",
    "Ciclo/Tarefa:",
    "Objetivo:",
    "Decisão:",
    "Status:",
    "Evidências:",
    "Bloqueios:",
    "Próximo passo:",
)


def _memory_text():
    return MEMORY_PATH.read_text(encoding="utf-8")


def _records(text):
    parts = re.split(r"(?m)(?=^## M-)", text)
    return [part for part in parts if part.startswith("## M-")]


def test_memory_has_eight_fields_per_record():
    records = _records(_memory_text())
    assert records, "A memória precisa ter pelo menos um registro."
    for record in records:
        for field in REQUIRED_FIELDS:
            assert field in record, f"Campo ausente em {record.splitlines()[0]}: {field}"


def test_memory_ids_are_unique_and_chronological():
    ids = re.findall(r"(?m)^## (M-\d{8}-\d{3}) —", _memory_text())
    assert ids
    assert len(ids) == len(set(ids))
    assert ids == sorted(ids)


def test_each_memory_record_references_verifiable_evidence():
    for record in _records(_memory_text()):
        evidence = next(line for line in record.splitlines() if line.startswith("- Evidências:"))
        assert re.search(r"\b[0-9a-f]{7,40}\b", evidence)
        assert re.search(r"\brun \d+\b", evidence)


def test_memory_contains_no_credentials_or_private_prompts():
    text = _memory_text()
    forbidden_patterns = (
        r"(?i)\b(?:API_KEY|GROQ_API_KEY|GEMINI_API_KEY)\s*=",
        r"(?i)\bBearer\s+\S+",
        r"\bsk-[A-Za-z0-9]{8,}\b",
        r"(?i)\b(?:system_prompt|user_prompt)\b",
    )
    for pattern in forbidden_patterns:
        assert re.search(pattern, text) is None


def test_memory_stays_below_archive_threshold():
    assert MEMORY_PATH.stat().st_size < 50 * 1024
