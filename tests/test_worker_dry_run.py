from pathlib import Path
import tempfile
import unittest

from muso.worker_dry_run import build_artifacts


class WorkerDryRunTests(unittest.TestCase):
    def test_builds_exactly_four_auditable_artifacts(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = build_artifacts(
                task_id="dry-run-12345-1",
                run_id="12345",
                base_sha="a" * 40,
                output_dir=Path(temporary) / "worker-runs" / "dry-run-12345-1",
            )
            self.assertEqual(
                sorted(path.name for path in output.iterdir()),
                ["DIFF.md", "PLAN.md", "REPORT.md", "TESTS.md"],
            )
            report = (output / "REPORT.md").read_text(encoding="utf-8")
            self.assertIn("no real queue task claimed", report)
            self.assertIn("Provider activity: none", report)

    def test_rejects_invalid_identifiers_and_paths(self):
        invalid = [
            ("../../main", "12345", "a" * 40),
            ("dry-run-abc-1", "abc", "a" * 40),
            ("dry-run-12345-1", "12345", "not-a-sha"),
        ]
        with tempfile.TemporaryDirectory() as temporary:
            for index, (task_id, run_id, base_sha) in enumerate(invalid):
                with self.subTest(task_id=task_id):
                    with self.assertRaises(ValueError):
                        build_artifacts(
                            task_id=task_id,
                            run_id=run_id,
                            base_sha=base_sha,
                            output_dir=Path(temporary) / str(index),
                        )

    def test_refuses_to_overwrite_existing_task_directory(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "existing"
            output.mkdir()
            with self.assertRaises(FileExistsError):
                build_artifacts(
                    task_id="dry-run-12345-1",
                    run_id="12345",
                    base_sha="a" * 40,
                    output_dir=output,
                )

    def test_worker_workflow_is_manual_idempotent_and_fail_closed(self):
        workflow = (
            Path(__file__).resolve().parents[1]
            / ".github"
            / "workflows"
            / "muso-worker.yml"
        )
        source = workflow.read_text(encoding="utf-8")
        self.assertIn("workflow_dispatch:", source)
        self.assertNotIn(r"\${{", source)
        self.assertIn("GH_TOKEN: ${{ github.token }}", source)
        self.assertIn("TASK_ID: dry-run-${{ github.run_id }}-${{ github.run_attempt }}", source)
        self.assertNotIn("schedule:", source)
        self.assertIn("group: muso-worker-dry-run", source)
        self.assertIn("Check for an existing open proof PR", source)
        self.assertIn('gh pr list --repo "$GITHUB_REPOSITORY" --state open --base main', source)
        self.assertIn("startswith(\"worker/dry-run-\")", source)
        self.assertIn("steps.idempotency.outputs.skip != 'true'", source)
        self.assertIn('BRANCH="worker/$TASK_ID"', source)
        self.assertIn("gh workflow run tests.yml --ref", source)
        self.assertIn("gh pr create", source)\n        self.assertIn("GitHub Actions is not permitted to create or approve pull requests", source)\n        self.assertIn("manual action required", source)\n        self.assertIn("GITHUB_STEP_SUMMARY", source)
        self.assertNotIn("gh pr merge", source)
        self.assertNotIn("--auto", source)
        self.assertNotIn("GEMINI_API_KEY", source)
        self.assertNotIn("GROQ_API_KEY", source)


if __name__ == "__main__":
    unittest.main()
