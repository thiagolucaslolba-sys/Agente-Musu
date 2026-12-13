from pathlib import Path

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
    assert "gh workflow run tests.yml --ref \"$BRANCH\"" in text
    assert "gh pr create" in text
    assert "Exact-head pytest CI failed" in text
    assert "gh pr merge" not in text
