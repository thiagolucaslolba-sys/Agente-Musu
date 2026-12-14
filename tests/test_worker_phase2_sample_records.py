import json
from pathlib import Path

def test_sample_records_are_valid():
    records = json.loads(Path("examples/worker_phase2/sample_records.json").read_text(encoding="utf-8"))
    assert len(records) == 3
    assert [records[0]["id"], records[1]["id"], records[2]["id"]] == ["sample-001", "sample-002", "sample-003"]
    for record in records:
        assert record["category"] == "demo"
        assert isinstance(record["value"], int)
        assert not isinstance(record["value"], bool)
        assert 0 <= record["value"] <= 100