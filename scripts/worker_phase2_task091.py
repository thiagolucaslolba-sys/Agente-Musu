"""Guarded manual Phase 2 worker. Provider output is never executed."""
from __future__ import annotations
import argparse, ast, json, os, re, sys
from pathlib import Path
from muso.budget import UsageBudget
from muso.providers.base import GenerationRequest
from muso.providers.groq import GroqProvider
from muso.providers.gemini import GeminiProvider
from muso.worker_phase2 import (
    parse_generated_json,
    reserve_phase2_provider_call,
    sanitized_failed_bytes_hex,
)

TASK = "TASK-20261212-091"
ALLOWED = {"examples/worker_phase2/sample_records.json", "tests/test_worker_phase2_sample_records.py"}
MAX_TOKENS = 512
SYSTEM = 'Return only JSON: {"files":[{"path":"...","content":"..."}]}. No markdown or extra files.'
TASK_PROMPT = """Create exactly two files for TASK-20261212-091, using only synthetic data.
examples/worker_phase2/sample_records.json must be a JSON array of exactly three objects:
sample-001, sample-002, sample-003; each object has only id, category='demo', value integer 0..100.
tests/test_worker_phase2_sample_records.py must be valid, minimal Python pytest source.
Use exactly this simple structure; replace no names and do not add helpers:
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
Use only the two imports shown, plain def test_...() functions, simple statements and assert expressions.
Allowed call names are ONLY: Path, loads, len, set, sorted, isinstance, resolve, read_text.
Do not use decorators, fixtures, parametrization, pytest helpers, additional imports, other calls,
multiline expressions, f-strings, lambdas, async syntax, try/except, or generated helper functions.
Keep each assert on one physical line. Do not put prompts, credentials, or unrelated text in comments/strings.
Return only the JSON envelope with exactly the two allowlisted files; no markdown or explanations.
Do not create other files, commands, scripts, credentials or external data."""
REVIEW_SYSTEM = 'Review independently. Return only JSON {"approved":true|false,"blockers":[],"summary":"..."}. Approve only with zero blockers.'


def state_dir():
    root = os.environ.get("RUNNER_TEMP")
    if not root: raise RuntimeError("runner temp unavailable")
    path = Path(root) / "muso-phase2-091"
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    return path


def pending_task():
    lines = Path("CENTRAL/QUEUE.md").read_text(encoding="utf-8").splitlines()
    matches = [line for line in lines if line.startswith(f"- [ ] [{TASK}]")]
    if len(matches) != 1: raise RuntimeError("TASK-091 not uniquely pending")


def parse_object(text):
    try: result = json.loads(text)
    except (TypeError, json.JSONDecodeError): raise RuntimeError("provider JSON invalid") from None
    if not isinstance(result, dict): raise RuntimeError("provider envelope invalid")
    return result


def _safe_syntax_preview(line, *secrets):
    """Return punctuation-level context; redact every word, literal, and comment."""
    preview = (line or "").strip()[:240]
    preview = re.sub(r"#.*$", "# [COMMENT REDACTED]", preview)
    for secret in secrets:
        if isinstance(secret, str) and secret:
            preview = preview.replace(secret, "[REDACTED]")
    preview = re.sub(r"[A-Za-z0-9_]+", "[REDACTED]", preview)
    return preview[:180]


def validate_test_source(source, *, secrets=()):
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        message = _safe_exception_detail(RuntimeError(exc.msg or "invalid syntax"), *secrets, SYSTEM, TASK_PROMPT, REVIEW_SYSTEM)
        snippet = _safe_syntax_preview(exc.text, *secrets, SYSTEM, TASK_PROMPT, REVIEW_SYSTEM)
        line = exc.lineno if isinstance(exc.lineno, int) else "unavailable"
        column = exc.offset if isinstance(exc.offset, int) else "unavailable"
        raise RuntimeError(
            f"generated pytest syntax invalid: line={line}; column={column}; "
            f"message={message}; snippet={json.dumps(snippet, ensure_ascii=True)}"
        ) from None
    allowed = {"json", "pathlib", "pytest"}
    banned = {"eval", "exec", "compile", "__import__", "open", "input", "subprocess",
              "socket", "requests", "urlopen", "Popen", "system"}
    allowed_calls = {"Path", "loads", "len", "set", "sorted", "isinstance", "resolve", "read_text"}
    allowed_detail = ",".join(sorted(allowed_calls))
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            target = node.func.id if isinstance(node.func, ast.Name) else node.func.attr if isinstance(node.func, ast.Attribute) else ast.unparse(node.func)
            if target not in allowed_calls:
                # Report only the callable expression, never arguments or source lines:
                # generated arguments can contain prompts, credentials, or private data.
                safe_target = re.sub(r"[^A-Za-z0-9_.]", "?", target)[:100] or "<unknown>"
                raise RuntimeError(
                    f"generated test call blocked: {safe_target}; allowed_calls=[{allowed_detail}]"
                )
        if isinstance(node, ast.Import):
            if any(a.name.split(".")[0] not in allowed for a in node.names):
                raise RuntimeError("generated test import blocked")
        if isinstance(node, ast.ImportFrom) and (node.module or "").split(".")[0] not in allowed:
            raise RuntimeError("generated test import blocked")
        if isinstance(node, ast.Name) and node.id in banned:
            raise RuntimeError("generated test operation blocked")
        if isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            raise RuntimeError("generated private attribute blocked")
    if not any(isinstance(n, ast.FunctionDef) and n.name.startswith("test_") for n in tree.body):
        raise RuntimeError("generated pytest tests missing")


def _safe_preview(value, *secrets):
    """Return only a short, credential- and prompt-redacted prefix."""
    preview = value[:96]
    for secret in secrets:
        if isinstance(secret, str) and secret:
            preview = preview.replace(secret, "[REDACTED]")
            if len(secret) > 24:
                preview = preview.replace(secret[:96], "[PROMPT REDACTED]")
    preview = _safe_exception_detail(RuntimeError(preview), *secrets)
    return preview[:160]


def _provider_metadata_detail(metadata):
    if not isinstance(metadata, dict):
        return "provider_http_status=unavailable; provider_metadata=unavailable"
    fields = ("http_status", "model", "finish_reason", "prompt_tokens", "completion_tokens", "content_type")
    parts = []
    for field in fields:
        value = metadata.get(field)
        if value is None:
            value = "unavailable"
        elif isinstance(value, str):
            value = re.sub(r"[^A-Za-z0-9_./:+ -]", "?", value)[:100]
        elif isinstance(value, bool) or not isinstance(value, int):
            value = "unavailable"
        parts.append(f"provider_{field}={value}")
    return "; ".join(parts)


def validate_files(envelope, *, provider_metadata=None, secrets=()):
    if not isinstance(envelope, dict):
        raise RuntimeError(
            "file envelope invalid: file=candidate.json; field=root; expected=object"
        )
    missing = {"files"} - set(envelope)
    unexpected = set(envelope) - {"files"}
    if missing or unexpected:
        missing_fields = ",".join(sorted(missing)) or "none"
        raise RuntimeError(
            "file envelope invalid: file=candidate.json; "
            f"missing_fields={missing_fields}; unexpected_field_count={len(unexpected)}"
        )
    if not isinstance(envelope["files"], list):
        raise RuntimeError(
            "file envelope invalid: file=candidate.json; field=files; expected=list"
        )
    files = {}
    for index, item in enumerate(envelope["files"]):
        if not isinstance(item, dict):
            raise RuntimeError(
                f"file envelope invalid: file=candidate.json; field=files[{index}]; expected=object"
            )
        missing = {"path", "content"} - set(item)
        unexpected = set(item) - {"path", "content"}
        if missing or unexpected:
            missing_fields = ",".join(sorted(missing)) or "none"
            raise RuntimeError(
                f"file envelope invalid: file=candidate.json; entry={index}; "
                f"missing_fields={missing_fields}; unexpected_field_count={len(unexpected)}"
            )
        path, content = item["path"], item["content"]
        if not isinstance(path, str):
            raise RuntimeError(
                f"file envelope invalid: file=candidate.json; field=files[{index}].path; expected=string"
            )
        if path not in ALLOWED or path in files:
            raise RuntimeError(
                f"file envelope invalid: file=candidate.json; field=files[{index}].path; reason=not_allowlisted_or_duplicate"
            )
        if not isinstance(content, str):
            raise RuntimeError(
                f"file envelope invalid: file=candidate.json; field=files[{index}].content; expected=string"
            )
        if len(content.encode("utf-8")) > 16000: raise RuntimeError("file too large")
        files[path] = content
    if set(files) != ALLOWED: raise RuntimeError("exactly two allowlisted files required")
    records_text = files["examples/worker_phase2/sample_records.json"]
    try:
        records = parse_generated_json(records_text)
    except json.JSONDecodeError as exc:
        preview = _safe_preview(records_text, *secrets, SYSTEM, TASK_PROMPT, REVIEW_SYSTEM)
        byte_length, byte_hex = sanitized_failed_bytes_hex(
            records_text, *secrets, SYSTEM, TASK_PROMPT, REVIEW_SYSTEM
        )
        metadata = _provider_metadata_detail(provider_metadata)
        raise RuntimeError(
            "origin=generated_file_content; path=examples/worker_phase2/sample_records.json; "
            f"json_error={exc.msg}; line={exc.lineno}; column={exc.colno}; pos={exc.pos}; "
            f"preview={json.dumps(preview, ensure_ascii=True)}; "
            f"failed_utf8_length={byte_length}; failed_utf8_hex={byte_hex}; {metadata}"
        ) from None
    ids = ["sample-001", "sample-002", "sample-003"]
    if not isinstance(records, list) or len(records) != 3: raise RuntimeError("exactly three records required")
    if any(not isinstance(r, dict) or set(r) != {"id", "category", "value"} for r in records):
        raise RuntimeError("record fields invalid")
    if [r["id"] for r in records] != ids: raise RuntimeError("synthetic IDs invalid")
    if any(r["category"] != "demo" for r in records): raise RuntimeError("category invalid")
    if any(isinstance(r["value"], bool) or not isinstance(r["value"], int) or not 0 <= r["value"] <= 100 for r in records):
        raise RuntimeError("synthetic value invalid")
    validate_test_source(files["tests/test_worker_phase2_sample_records.py"], secrets=secrets)
    return files


def _safe_exception_detail(exc, *secrets):
    """Return a bounded diagnostic message with credential-like values redacted."""
    message = str(exc).strip() or type(exc).__name__
    for secret in secrets:
        if isinstance(secret, str) and secret:
            message = message.replace(secret, "[REDACTED]")
    message = re.sub(r"(?i)\bBearer\s+[^\s,;]+", "Bearer [REDACTED]", message)
    message = re.sub(r"(?i)\bgsk_[A-Za-z0-9_-]{8,}\b", "[REDACTED]", message)
    message = re.sub(r"(?i)\bAIza[0-9A-Za-z_-]{20,}\b", "[REDACTED]", message)
    message = re.sub(
        r"(?i)(?:x-goog-api-key|api[_-]?key)\s*[:=]\s*['\"]?[^\s,'\"]+",
        r"[REDACTED]",
        message,
    )
    status = getattr(exc, "status_code", None) or getattr(exc, "code", None)
    if isinstance(status, int) and not isinstance(status, bool) and 100 <= status <= 599:
        if not re.search(rf"(?i)\bHTTP\s+{status}\b|\bstatus\s+{status}\b", message):
            message = f"{message} (HTTP {status})"
    return " ".join(message.split())[:600]


def provider_call(name, system, prompt, key_name):
    key = os.environ.get(key_name, "")
    if not key: raise RuntimeError("required secret missing")
    ledger = Path("data/usage.json")
    if not ledger.is_file(): raise RuntimeError("versioned ledger missing")
    budget = UsageBudget(storage_path=ledger)
    reservation = reserve_phase2_provider_call(budget, provider=name, system_prompt=system,
        user_prompt=prompt, max_output_tokens=MAX_TOKENS)
    try:
        adapter = (GroqProvider(enabled=True, api_key=key) if name == "groq"
                   else GeminiProvider(enabled=True, api_key=key))
        result = adapter.generate(GenerationRequest(system_prompt=system, user_prompt=prompt,
            max_output_tokens=MAX_TOKENS))
        budget.record_result(reservation, input_tokens=result.input_tokens, output_tokens=result.output_tokens)
        envelope = parse_object(result.text)
        return envelope, getattr(result, "response_metadata", None)
    except Exception as exc:
        try: budget.record_failure(reservation)
        except Exception: pass
        detail = _safe_exception_detail(exc, key)
        raise RuntimeError(f"{name} provider call failed: {detail}") from None


def generate():
    pending_task()
    envelope, metadata = provider_call("groq", SYSTEM, TASK_PROMPT, "GROQ_API_KEY")
    candidate = validate_files(
        envelope,
        provider_metadata=metadata,
        secrets=(os.environ.get("GROQ_API_KEY", ""), SYSTEM, TASK_PROMPT),
    )
    # Persist the same public envelope contract consumed by review(); do not
    # serialize validate_files()' internal path->content mapping directly.
    persisted_envelope = {
        "files": [
            {"path": relative, "content": candidate[relative]}
            for relative in sorted(candidate)
        ]
    }
    (state_dir() / "candidate.json").write_text(
        json.dumps(persisted_envelope, ensure_ascii=False), encoding="utf-8"
    )
    print("Groq proposal validated; response withheld.")


def review():
    path = state_dir() / "candidate.json"
    if not path.is_file(): raise RuntimeError("candidate missing")
    try:
        envelope = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            "file envelope invalid: file=candidate.json; field=json; "
            f"reason=invalid_json; line={exc.lineno}; column={exc.colno}"
        ) from None
    files = validate_files(envelope)
    prompt = json.dumps({"task": TASK, "allowed_paths": sorted(ALLOWED), "files": files}, ensure_ascii=False)
    review, _metadata = provider_call("gemini", REVIEW_SYSTEM, prompt, "GEMINI_API_KEY")
    if set(review) != {"approved", "blockers", "summary"} or review["approved"] is not True or review["blockers"] != []:
        raise RuntimeError("Gemini did not approve without blockers")
    (state_dir() / "approved.json").write_text('{"approved":true,"blockers":[]}', encoding="utf-8")
    print("Gemini review approved; response withheld.")


def publish():
    root = state_dir()
    if not (root / "approved.json").is_file() or not (root / "candidate.json").is_file():
        raise RuntimeError("approval evidence missing")
    if json.loads((root / "approved.json").read_text()) != {"approved": True, "blockers": []}:
        raise RuntimeError("approval invalid")
    files = validate_files(json.loads((root / "candidate.json").read_text(encoding="utf-8")))
    for relative, content in files.items():
        path = Path(relative); path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    print("Reviewed synthetic files materialized; no generated code executed.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=("generate", "review", "publish"))
    try:
        phase = parser.parse_args().phase
        {"generate": generate, "review": review, "publish": publish}[phase]()
    except Exception as exc:
        detail = _safe_exception_detail(
            exc,
            os.environ.get("GROQ_API_KEY", ""),
            os.environ.get("GEMINI_API_KEY", ""),
            os.environ.get("GOOGLE_API_KEY", ""),
        )
        print(f"Phase 2 stopped safely ({type(exc).__name__}): {detail}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__": raise SystemExit(main())
