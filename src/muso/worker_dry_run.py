"""Create one deterministic, synthetic worker task without network or provider access."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

_TASK_ID = re.compile(r"^dry-run-[0-9]+-[0-9]+$")
_SHA = re.compile(r"^[0-9a-f]{40}$")


def build_artifacts(*, task_id: str, run_id: str, base_sha: str, output_dir: str | Path) -> Path:
    """Write the plan, diff, test record, and report for one synthetic task."""
    if not isinstance(task_id, str) or not _TASK_ID.fullmatch(task_id):
        raise ValueError("task_id must be dry-run-<run_id>-<attempt>.")
    if not isinstance(run_id, str) or not run_id.isdigit():
        raise ValueError("run_id must contain decimal digits only.")
    if not isinstance(base_sha, str) or not _SHA.fullmatch(base_sha):
        raise ValueError("base_sha must be a 40-character lowercase commit SHA.")

    destination = Path(output_dir)
    if destination.exists():
        raise FileExistsError("The synthetic task output directory already exists.")
    destination.mkdir(parents=True)

    contents = {
        "PLAN.md": (
            f"# Synthetic worker plan — {task_id}\n\n"
            "## Objective\n"
            "Prove one bounded worker cycle without selecting or modifying a real task.\n\n"
            "## Scope\n"
            "- Create exactly one synthetic task for this workflow run.\n"
            "- Produce auditable plan, diff, test, and report artifacts.\n"
            "- Open a pull request only after exact-head CI succeeds.\n\n"
            "## Explicit exclusions\n"
            "- No provider keys, credentials, or provider calls.\n"
            "- No generated-code execution, deployment, or automatic merge.\n"
            "- No direct push to main.\n"
        ),
        "DIFF.md": (
            f"# Synthetic diff — {task_id}\n\n"
            "This task changes only its own worker-runs evidence directory.\n"
            "No application source, queue state, budget ledger, workflow permissions, "
            "or production data is modified by the task artifacts.\n"
        ),
        "TESTS.md": (
            f"# Test record — {task_id}\n\n"
            "- Local worker contract: python -m unittest discover -s tests -p "
            "test_worker_dry_run.py.\n"
            "- Repository CI: the read-only Tests workflow is dispatched against "
            "the newly pushed branch and must succeed for its exact head SHA.\n"
            "- No provider, network, or generated-code test is performed.\n"
        ),
        "REPORT.md": (
            f"# Worker dry-run report — {task_id}\n\n"
            f"- Task ID: {task_id}\n"
            f"- Workflow run: {run_id}\n"
            f"- Base commit: {base_sha}\n"
            "- Result: synthetic artifacts prepared; no real queue task claimed.\n"
            "- Provider activity: none.\n"
            "- Automatic merge: disabled; human review and specific D-019 authorization remain required.\n"
        ),
    }
    for name, content in contents.items():
        (destination / name).write_text(content, encoding="utf-8")
    return destination


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task-id", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--base-sha", required=True)
    parser.add_argument("--output-dir", required=True)
    args = parser.parse_args()
    path = build_artifacts(task_id=args.task_id, run_id=args.run_id, base_sha=args.base_sha, output_dir=args.output_dir)
    print(f"Prepared one synthetic task: {args.task_id} ({path})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
