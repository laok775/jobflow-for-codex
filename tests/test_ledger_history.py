from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from test_cli_workflows import run_script

MON = "2026-01-05"
TUE = "2026-01-06"
WED = "2026-01-07"
FIRST = {"job_id": "a", "platform": "BOSS", "status": "contacted", "last_action_at": MON}


class LedgerHistoryTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.ledger = Path(directory.name) / "ledger.jsonl"

    def write(self, *rows):
        self.ledger.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")

    def upsert(self, record, *, success=True):
        path = self.ledger.with_suffix(".json")
        path.write_text(json.dumps(record), encoding="utf-8")
        result = run_script("upsert_ledger.py", "--ledger", str(self.ledger), "--record-file", str(path))
        if success:
            self.assertEqual(result.returncode, 0, result.stderr)
            rows = self.ledger.read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(rows), 1)
            return json.loads(rows[0])
        self.assertNotEqual(result.returncode, 0)

    def report(self, day):
        result = run_script("summarize_day.py", "--ledger", str(self.ledger), "--date", day)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def counts(self, day):
        result = run_script("check_targets.py", "--ledger", str(self.ledger), "--date", day,
                            "--boss", "0", "--liepin", "0", "--zhaopin", "1")
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)["actual"]

    def test_resumes_and_first_contact_keep_their_own_dates(self):
        self.upsert(FIRST)
        self.upsert(dict(FIRST, status="resume_sent", last_action_at=TUE))
        self.assertEqual(self.counts(MON)["BOSS"], 1)
        self.assertEqual(self.counts(TUE)["BOSS"], 0)
        self.upsert({"job_id": "a", "status": "interviewed", "last_action_at": WED})
        self.assertIn("- Resumes sent: 1", self.report(TUE))
        self.assertIn("- Resumes sent: 0", self.report(WED))

    def test_partial_update_preserves_identity_and_previous_stages(self):
        self.write(dict(FIRST, status="interviewed", contacted_at=MON, notes="private"))
        row = self.upsert({"job_id": "a", "status": "withdrawn", "last_action_at": TUE})
        self.assertEqual(row["platform"], "BOSS")
        self.assertEqual(row["contacted_at"], MON)
        self.assertEqual(row["notes"], "private")
        self.assertIn("interviewed", row["jobflow_milestones"])
        row = self.upsert({"job_id": "a", "notes": "revised"})
        self.assertEqual(row["status"], "withdrawn")

    def test_rechecking_a_resume_does_not_send_it_again(self):
        self.write(dict(FIRST, status="resume_sent", last_reviewed_at=TUE))
        self.assertIn("- Resumes sent: 0", self.report(TUE))

    def test_interview_day_is_not_an_invented_first_contact(self):
        self.write(dict(FIRST, status="interviewed"))
        row = self.upsert(dict(FIRST, status="withdrawn", last_action_at=TUE))
        self.assertFalse(row.get("contacted_at"))
        self.assertIn("interviewed", row["jobflow_milestones"])

    def test_patch_cannot_borrow_an_old_event_date(self):
        self.write(FIRST)
        row = self.upsert({"job_id": "a", "status": "resume_sent"})
        self.assertFalse(row.get("resume_sent_at"))
        self.assertIn("- Resumes sent: 0", self.report(MON))
        self.assertEqual(self.counts(MON)["BOSS"], 1)

    def test_anonymous_or_conflicting_records_cannot_damage_existing_jobs(self):
        self.write(dict(FIRST, job_url="https://example.com/1"))
        original = self.ledger.read_bytes()
        for fields in ({"platform": "BOSS", "status": "contacted"},
                       dict(FIRST, platform="Liepin"),
                       dict(FIRST, job_id="other", job_url="https://example.com/1")):
            with self.subTest(record=fields):
                self.upsert(fields, success=False)
                self.assertEqual(self.ledger.read_bytes(), original)

    def test_reports_fail_on_malformed_ledger_instead_of_claiming_success(self):
        self.ledger.write_text("{invalid}", encoding="utf-8")
        for script in ("check_targets.py", "summarize_day.py"):
            with self.subTest(script=script):
                result = run_script(script, "--ledger", str(self.ledger))
                self.assertNotEqual(result.returncode, 0)
                self.assertNotIn("Traceback", result.stderr)

    def test_no_negative_updates_or_cancellation_of_unrelated_updates(self):
        old = dict(FIRST, contacted_at=MON, last_action_at=TUE, last_reviewed_at=TUE)
        self.write(old)
        self.assertIn("- Status updates: 0", self.report(MON))
        self.write(old, dict(FIRST, job_id="b", contacted_at="2026-01-04"))
        self.assertIn("- Status updates: 1", self.report(MON))

    def test_unconfirmed_items_do_not_fill_targets(self):
        self.write(*(dict(FIRST, job_id=str(i), platform="智联", status=status)
                     for i, status in enumerate(["needs_user_action", "needs_review", "not_suitable",
                                                 "rejected", "withdrawn", "no_response"])),
                   dict(FIRST, platform="Zhaopin", status="needs_user_action", contacted_at=MON),
                   dict(FIRST, job_id="b", last_action_at="", last_reviewed_at=MON))
        self.assertEqual(self.counts(MON), {"BOSS": 0, "Liepin": 0, "Zhaopin": 1})

    def test_duplicates_share_earliest_contact_across_ids_and_urls(self):
        url = "https://example.com/job/1"
        self.write(dict(FIRST, job_url=url), dict(FIRST, job_id="b", job_url=url, platform="BOSS直聘"),
                   dict(FIRST, job_id="b", last_action_at=TUE, status="resume_sent"),
                   dict(FIRST, job_id="c", platform="Liepin", job_url=url))
        self.assertEqual(self.counts(MON), {"BOSS": 1, "Liepin": 1, "Zhaopin": 0})
        self.assertEqual(self.counts(TUE)["BOSS"], 0)
        self.assertIn("- Total contacted: 2", self.report(MON))

    def test_old_zhaopin_id_is_retained_on_url_match(self):
        old = dict(FIRST, platform="智联招聘", job_id="old-id", job_url="https://example.com/1")
        self.write(old)
        row = self.upsert({"platform": "Zhaopin", "job_url": old["job_url"],
                           "status": "resume_sent", "last_action_at": TUE})
        self.assertEqual(row["job_id"], "old-id")
        self.assertEqual(row["contacted_at"], MON)

    def test_invalid_updates_leave_ledger_untouched(self):
        self.write(FIRST)
        original = self.ledger.read_bytes()
        for field in ({"platform": ""}, {"last_action_at": "invalid"}, {"jobflow_milestones": "offer"}):
            with self.subTest(field=field):
                self.upsert({"job_id": "a", **field}, success=False)
                self.assertEqual(self.ledger.read_bytes(), original)

    def test_ambiguous_id_is_rejected(self):
        self.write(FIRST, FIRST)
        before = self.ledger.read_bytes()
        self.upsert(dict(FIRST, status="offer"), success=False)
        self.assertEqual(self.ledger.read_bytes(), before)

    def test_partial_update_cannot_reassign_another_jobs_url(self):
        self.write(dict(FIRST, job_url="https://example.com/a"),
                   dict(FIRST, job_id="b", job_url="https://example.com/b"))
        before = self.ledger.read_bytes()
        self.upsert({"job_id": "a", "job_url": "https://example.com/b"}, success=False)
        self.assertEqual(self.ledger.read_bytes(), before)

    def test_migration_does_not_collapse_distinct_unidentified_jobs(self):
        row = {"platform": "BOSS", "company": "Example", "status": "contacted"}
        self.write(dict(row, recruiter="Recruiter A", last_action_at=MON),
                   dict(row, recruiter="Recruiter B", last_action_at=TUE))
        output = self.ledger.with_name("migrated.jsonl")
        result = run_script("migrate_ledger.py", "--ledger", str(self.ledger), "--output", str(output))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.ledger = output
        self.assertEqual(self.counts(MON)["BOSS"], 1)
        self.assertEqual(self.counts(TUE)["BOSS"], 1)

    def test_migration_never_overwrites_source(self):
        self.write(FIRST)
        before = self.ledger.read_bytes()
        result = run_script("migrate_ledger.py", "--ledger", str(self.ledger),
                            "--output", str(self.ledger), "--overwrite")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.ledger.read_bytes(), before)
