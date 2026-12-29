from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from test_cli_workflows import run_script


class FunnelTests(unittest.TestCase):
    def setUp(self) -> None:
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.workspace = Path(workspace.name)
        self.ledger = self.workspace / "data" / "job_search" / "applications.jsonl"
        self.ledger.parent.mkdir(parents=True)

    def json_report(self, rows: list[dict]) -> dict:
        self.ledger.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
        result = run_script("funnel.py", "--ledger", str(self.ledger), "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertTrue(report["ok"])
        return report

    def test_empty_ledger_has_zero_counts_and_rates(self) -> None:
        report = self.json_report([])
        self.assertEqual(report["counts"], {"contacted": 0, "recruiter_replied": 0, "interviewed": 0, "offer": 0})
        self.assertEqual(report["rates_pct"], {"recruiter_replied": 0, "interviewed": 0, "offer": 0})

    def test_every_rate_uses_confirmed_contacts_as_its_denominator(self) -> None:
        rows = [
            {"platform": "BOSS", "job_id": "1", "status": "contacted"},
            {"platform": "智联", "job_id": "2", "status": "已发简历", "status_stage": "initial_application"},
            {"platform": "BOSS", "job_id": "3", "status": "recruiter_replied"},
            {"platform": "Liepin", "job_id": "4", "status": "interview_scheduled"},
            {"platform": "BOSS", "job_id": "5", "status": "interviewed"},
            {"platform": "Liepin", "job_id": "6", "status": "offer"},
            {"platform": "BOSS", "job_id": "7", "status": "needs_review"},
            {"platform": "智联", "job_id": "8", "status": "needs_user_action", "last_action_at": "2026-10-01"},
        ]
        report = self.json_report(rows)
        self.assertEqual(report["counts"], {"contacted": 6, "recruiter_replied": 4, "interviewed": 2, "offer": 1})
        self.assertEqual(report["rates_pct"], {"recruiter_replied": 66.67, "interviewed": 33.33, "offer": 16.67})

    def test_duplicate_ids_and_platform_urls_retain_each_milestone_once(self) -> None:
        rows = [
            {"platform": "BOSS", "job_id": "1", "status": "interviewed"},
            {"platform": "BOSS", "job_id": "1", "status": "rejected"},
            {"platform": "智联", "job_url": "https://example.org/2", "job_id": "old", "status": "offer"},
            {"platform": "Zhaopin", "job_url": "https://example.org/2", "job_id": "new", "status": "offer"},
        ]
        report = self.json_report(rows)
        self.assertEqual(report["counts"], {"contacted": 2, "recruiter_replied": 2, "interviewed": 2, "offer": 1})

    def test_single_row_retains_earlier_progress_after_withdrawal(self) -> None:
        row = {
            "platform": "Liepin",
            "status": "withdrawn",
            "jobflow_milestones": ["contacted", "recruiter_replied", "interviewed"],
        }
        report = self.json_report([row])
        self.assertEqual(report["counts"], {"contacted": 1, "recruiter_replied": 1, "interviewed": 1, "offer": 0})

    def test_default_workspace_report_explains_inferences_without_private_details(self) -> None:
        row = {"platform": "BOSS", "status": "offer", "company": "Private Co"}
        self.ledger.write_text(json.dumps(row), encoding="utf-8")
        result = run_script("funnel.py", "--workspace", str(self.workspace))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("# JobFlow Funnel", result.stdout)
        self.assertIn("| Offers | 1 | 100.00% |", result.stdout)
        self.assertIn("offer implies a completed interview", result.stdout)
        self.assertNotIn("Private Co", result.stdout)

    def test_invalid_input_fails_without_partial_statistics(self) -> None:
        for invalid in (b"not json", b'{"status":"contacted"}', b"\xff\xfe"):
            with self.subTest(invalid=invalid):
                self.ledger.write_bytes(b'{"platform":"BOSS","status":"contacted"}\n' + invalid)
                result = run_script("funnel.py", "--ledger", str(self.ledger), "--json")
                self.assertEqual(result.returncode, 1, result.stderr)
                report = json.loads(result.stdout)
                self.assertFalse(report["ok"])
                self.assertTrue(report["errors"])
                self.assertNotIn("counts", report)

    def test_missing_ledger_returns_a_clear_error_in_markdown_mode(self) -> None:
        result = run_script("funnel.py", "--ledger", str(self.ledger))
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("file not found", result.stderr)
        self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
