import sys
from pathlib import Path

import pytest

from scripts import worker_phase2_task091 as worker

ROOT = Path(__file__).resolve().parents[1]


def test_phase2_workflow_is_manual_only():
    text = (ROOT / ".github/workflows/muso-worker-phase2.yml").read_text(encoding="utf-8")
    header = text.split("\npermissions:", 1)[0]
    assert "workflow_dispatch:" in header
    assert "schedule:" not in header and "cron:" not in header
    assert "pull_request:" not in header and "push:" not in header


def test_secrets_are_checked_by_presence_only_and_isolated_by_step():
    text = (ROOT / ".github/workflows/muso-worker-phase2.yml").read_text(encoding="utf-8")
    assert "secrets.GROQ_API_KEY" in text and "secrets.GEMINI_API_KEY" in text
    assert 'GROQ_API_KEY:-' in text
    assert 'GEMINI_API_KEY:-' in text
    assert "echo \"$GROQ_API_KEY\"" not in text and "echo \"$GEMINI_API_KEY\"" not in text
    groq = text.split("- name: Groq executor", 1)[1].split("- name: Gemini", 1)[0]
    gemini = text.split("- name: Gemini", 1)[1].split("- name: Publish", 1)[0]
    assert "GROQ_API_KEY:" in groq and "GEMINI_API_KEY:" not in groq
    assert "GEMINI_API_KEY:" in gemini and "GROQ_API_KEY:" not in gemini


def test_runner_uses_preflight_and_exact_allowlist_without_execution():
    source = (ROOT / "scripts/worker_phase2_task091.py").read_text(encoding="utf-8")
    assert "reserve_phase2_provider_call(" in source
    assert "UsageBudget(storage_path=ledger)" in source
    assert "UsageBudget.from_environment" not in source
    assert '"examples/worker_phase2/sample_records.json"' in source
    assert '"tests/test_worker_phase2_sample_records.py"' in source
    assert "GroqProvider(enabled=True" in source and "GeminiProvider(enabled=True" in source
    assert "ast.parse(source)" in source
    assert "exec(" not in source and "eval(" not in source
    assert "import subprocess" not in source and "subprocess." not in source


def test_runner_opens_pr_but_never_merges():
    text = (ROOT / ".github/workflows/muso-worker-phase2.yml").read_text(encoding="utf-8")
    assert 'gh workflow run tests.yml --ref "$BRANCH"' in text
    assert "gh pr create" in text
    assert "Exact-head pytest CI failed" in text
    assert "gh pr merge" not in text


def test_groq_failure_log_preserves_detail_and_http_status_but_redacts_secret(
    monkeypatch, tmp_path, capsys
):
    secret = "gsk_synthetic_test_secret_123456789"
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("GROQ_API_KEY", secret)
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "usage.json").write_text(
        '{"version":1,"days":{}}', encoding="utf-8"
    )

    class FakeBudget:
        def __init__(self, storage_path):
            self.failed = False

        def record_failure(self, reservation):
            self.failed = True

        def record_result(self, *args, **kwargs):
            raise AssertionError("failure fixture must not record a result")

    class FakeGroq:
        def __init__(self, **kwargs):
            pass

        def generate(self, request):
            raise RuntimeError(
                f"Groq retornou message.content vazio (HTTP 200; finish_reason=length; credential={secret})"
            )

    monkeypatch.setattr(worker, "UsageBudget", FakeBudget)
    monkeypatch.setattr(worker, "reserve_phase2_provider_call", lambda *a, **k: "reservation")
    monkeypatch.setattr(worker, "GroqProvider", FakeGroq)
    monkeypatch.setattr(
        worker,
        "generate",
        lambda: worker.provider_call("groq", "offline system", "offline prompt", "GROQ_API_KEY"),
    )
    monkeypatch.setattr(sys, "argv", ["worker_phase2_task091.py", "generate"])

    assert worker.main() == 1
    logged = capsys.readouterr().err
    assert "RuntimeError" in logged
    assert "HTTP 200" in logged
    assert "finish_reason=length" in logged
    assert "message.content vazio" in logged
    assert "[REDACTED]" in logged
    assert secret not in logged


def test_safe_exception_detail_extracts_status_code_when_available():
    error = RuntimeError("upstream quota exhausted")
    error.status_code = 503
    assert worker._safe_exception_detail(error) == "upstream quota exhausted (HTTP 503)"


def test_generated_file_json_failure_identifies_origin_and_logs_sanitized_preview_and_provider_metadata():
    secret = "gsk_synthetic_test_secret_123456789"
    malformed = '{"records": [Bearer ' + secret + ', "prompt": "' + worker.TASK_PROMPT + '"}'
    envelope = {"files": [
        {"path": "examples/worker_phase2/sample_records.json", "content": malformed},
        {"path": "tests/test_worker_phase2_sample_records.py", "content": "def test_placeholder():\\n    assert True\\n"},
    ]}
    with pytest.raises(RuntimeError) as caught:
        worker.validate_files(
            envelope,
            provider_metadata={
                "http_status": 200,
                "model": "openai/gpt-oss-20b",
                "finish_reason": "stop",
                "prompt_tokens": 123,
                "completion_tokens": 256,
                "content_type": "application/json",
            },
            secrets=(secret, worker.TASK_PROMPT),
        )
    message = str(caught.value)
    assert "origin=generated_file_content" in message
    assert "path=examples/worker_phase2/sample_records.json" in message
    assert "provider_http_status=200" in message
    assert "provider_model=openai/gpt-oss-20b" in message
    assert "provider_finish_reason=stop" in message
    assert "provider_completion_tokens=256" in message
    assert "preview=" in message
    assert secret not in message
    assert worker.TASK_PROMPT not in message


def test_provider_call_returns_success_response_metadata(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("GROQ_API_KEY", "synthetic-key")
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "usage.json").write_text('{"version":1,"days":{}}', encoding="utf-8")

    class FakeBudget:
        def __init__(self, storage_path): pass
        def record_result(self, *args, **kwargs): pass
        def record_failure(self, reservation): raise AssertionError("unexpected failure")

    class FakeGroq:
        def __init__(self, **kwargs): pass
        def generate(self, request):
            from muso.providers.base import GenerationResult
            return GenerationResult(
                provider="groq", model="openai/gpt-oss-20b", text='{"files": []}',
                input_tokens=10, output_tokens=20,
                response_metadata={"http_status": 200, "finish_reason": "stop"},
            )

    monkeypatch.setattr(worker, "UsageBudget", FakeBudget)
    monkeypatch.setattr(worker, "reserve_phase2_provider_call", lambda *a, **k: "reservation")
    monkeypatch.setattr(worker, "GroqProvider", FakeGroq)
    envelope, metadata = worker.provider_call("groq", "offline system", "offline prompt", "GROQ_API_KEY")
    assert envelope == {"files": []}
    assert metadata == {"http_status": 200, "finish_reason": "stop"}


def test_safe_preview_redacts_known_prompt_prefixes():
    preview = worker._safe_preview(worker.TASK_PROMPT, worker.TASK_PROMPT)
    assert "[PROMPT REDACTED]" in preview
    assert "Create exactly two files" not in preview


def test_generate_persists_the_same_file_envelope_that_review_consumes(monkeypatch, tmp_path):
    expected_files = {
        "examples/worker_phase2/sample_records.json": (
            '[{"id":"sample-001","category":"demo","value":42},'
            '{"id":"sample-002","category":"demo","value":7},'
            '{"id":"sample-003","category":"demo","value":99}]'
        ),
        "tests/test_worker_phase2_sample_records.py": (
            "import json\nfrom pathlib import Path\n\n"
            "def test_sample_records_are_valid():\n"
            "    records = json.loads(Path('examples/worker_phase2/sample_records.json').read_text(encoding='utf-8'))\n"
            "    assert len(records) == 3\n"
            "    for record in records:\n"
            "        assert record['category'] == 'demo'\n"
        ),
    }
    envelope = {"files": [
        {"path": path, "content": content}
        for path, content in expected_files.items()
    ]}
    monkeypatch.setattr(worker, "state_dir", lambda: tmp_path)
    monkeypatch.setattr(worker, "pending_task", lambda: None)
    monkeypatch.setattr(worker, "provider_call", lambda *args, **kwargs: (envelope, None))

    worker.generate()
    persisted = (tmp_path / "candidate.json").read_text(encoding="utf-8")
    parsed = __import__("json").loads(persisted)

    assert set(parsed) == {"files"}
    assert worker.validate_files(parsed) == expected_files


@pytest.mark.parametrize(
    ("envelope", "expected"),
    [
        ({}, "missing_fields=files"),
        ({"files": {}}, "field=files; expected=list"),
        ({"files": [{"path": "x"}]}, "missing_fields=content"),
        ({"files": [{"path": 7, "content": "safe"}]}, "field=files[0].path"),
    ],
)
def test_file_envelope_errors_identify_invalid_file_or_field_without_content(envelope, expected):
    with pytest.raises(RuntimeError) as caught:
        worker.validate_files(envelope)
    message = str(caught.value)
    assert "candidate.json" in message
    assert expected in message
    assert "safe" not in message
    assert worker.TASK_PROMPT not in message


def test_publish_path_check_lists_untracked_files_and_reports_both_sides(tmp_path):
    import subprocess

    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    examples = tmp_path / "examples" / "worker_phase2"
    tests = tmp_path / "tests"
    examples.mkdir(parents=True)
    tests.mkdir()
    (examples / "sample_records.json").write_text("[]", encoding="utf-8")
    (tests / "test_worker_phase2_sample_records.py").write_text(
        "def test_sample():\\n    assert True\\n", encoding="utf-8"
    )

    collapsed = subprocess.run(
        ["git", "-C", str(tmp_path), "status", "--short"],
        check=True, capture_output=True, text=True,
    ).stdout.splitlines()
    expanded = subprocess.run(
        ["git", "-C", str(tmp_path), "status", "--short", "--untracked-files=all"],
        check=True, capture_output=True, text=True,
    ).stdout.splitlines()

    assert sorted(line[3:] for line in collapsed) == ["examples/", "tests/"]
    assert sorted(line[3:] for line in expanded) == [
        "examples/worker_phase2/sample_records.json",
        "tests/test_worker_phase2_sample_records.py",
    ]

    workflow = (ROOT / ".github/workflows/muso-worker-phase2.yml").read_text(encoding="utf-8")
    assert "git status --short --untracked-files=all" in workflow
    assert 'echo "Expected paths:"' in workflow
    assert 'echo "Actual paths:"' in workflow


def test_publish_guard_ignores_runtime_ledger_and_python_cache_but_rejects_extras(tmp_path):
    import subprocess

    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    subprocess.run(["git", "config", "user.email", "test@example.invalid"], cwd=tmp_path, check=True)
    subprocess.run(["git", "config", "user.name", "Offline Test"], cwd=tmp_path, check=True)
    (tmp_path / ".gitignore").write_text("__pycache__/\n*.py[cod]\n", encoding="utf-8")
    ledger = tmp_path / "data" / "usage.json"
    ledger.parent.mkdir()
    ledger.write_text('{"version":1,"days":{}}', encoding="utf-8")
    subprocess.run(["git", "add", ".gitignore", "data/usage.json"], cwd=tmp_path, check=True)
    subprocess.run(["git", "commit", "-qm", "baseline"], cwd=tmp_path, check=True)
    ledger.write_text('{"version":1,"days":{"2026-12-14":{"calls":1}}}', encoding="utf-8")
    expected = [
        "examples/worker_phase2/sample_records.json",
        "tests/test_worker_phase2_sample_records.py",
    ]
    for relative in expected:
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("synthetic\\n", encoding="utf-8")
    cache = tmp_path / "src" / "muso" / "__pycache__" / "worker.cpython-312.pyc"
    cache.parent.mkdir(parents=True)
    cache.write_bytes(b"offline-cache")
    command = (
        "git status --short --untracked-files=all | "
        "awk '$2 != \"data/usage.json\" && $2 !~ /(^|\\/)__pycache__(\\/|$)/ "
        "&& $2 !~ /\\.py[co]$/ {print $2}' | sort"
    )
    actual = subprocess.run(
        ["bash", "-o", "pipefail", "-c", command],
        cwd=tmp_path, check=True, capture_output=True, text=True,
    ).stdout.splitlines()
    assert actual == expected
    (tmp_path / "unexpected.txt").write_text("must remain visible\\n", encoding="utf-8")
    actual_with_extra = subprocess.run(
        ["bash", "-o", "pipefail", "-c", command],
        cwd=tmp_path, check=True, capture_output=True, text=True,
    ).stdout.splitlines()
    assert actual_with_extra == sorted(expected + ["unexpected.txt"])
    assert actual_with_extra != sorted(expected)
    workflow = (ROOT / ".github/workflows/muso-worker-phase2.yml").read_text(encoding="utf-8")
    assert '$2 != "data/usage.json"' in workflow
    assert "__pycache__" in workflow and r"\.py[co]$" in workflow
    assert 'EXPECTED="$(printf' in workflow
    assert "git add examples/worker_phase2/sample_records.json tests/test_worker_phase2_sample_records.py" in workflow
    assert worker.ALLOWED == {
        "examples/worker_phase2/sample_records.json",
        "tests/test_worker_phase2_sample_records.py",
    }

    ignore_rules = (ROOT / ".gitignore").read_text(encoding="utf-8")
    assert "__pycache__/" in ignore_rules and "*.py[cod]" in ignore_rules