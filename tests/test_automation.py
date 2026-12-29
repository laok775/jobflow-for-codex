from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "jobflow" / "scripts"
RESUME_SWITCH = "safety.send_resume_when_clearly_requested"
LEGACY_RULE = (
    "5. If a recruiter clearly requests a resume and a matching resume path is configured, "
    "send the resume through the platform when possible and update status to `resume_sent`."
)


class AutomationTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.workspace = Path(temp.name).resolve() / "求职 workspace"
        self.root = self.workspace / "data" / "job_search"
        self.root.mkdir(parents=True)
        self.template = self.root / "automation_prompt.md"

    def run_cli(self, script: str, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-X", "utf8", str(SCRIPTS / script), "--workspace", str(self.workspace), *args],
            capture_output=True,
            encoding="utf-8",
        )

    def test_new_workspace_keeps_zhaopin_and_chat_resume_sends_opt_in(self) -> None:
        result = self.run_cli("init_jobflow.py")
        self.assertEqual(result.returncode, 0, result.stderr)
        profile = (self.root / "user_profile.yaml").read_text(encoding="utf-8")
        self.assertIn("  zhaopin:\n    enabled: false\n    per_slot_target: 0", profile)
        self.assertIn("  send_resume_when_clearly_requested: false", profile)
        self.assertIn(RESUME_SWITCH, self.template.read_text(encoding="utf-8"))

    def test_missing_template_uses_bundled_workflow_and_requires_permission(self) -> None:
        result = self.run_cli("build_automation_prompt.py")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("automation.execution_hours_local", result.stdout)
        self.assertIn(RESUME_SWITCH, result.stdout)
        self.assertIn("platforms.zhaopin.enabled", result.stdout)
        self.assertIn("needs_user_action", result.stdout)
        self.assertNotIn(LEGACY_RULE, result.stdout)

    def test_custom_template_keeps_local_instructions_below_authorization_rules(self) -> None:
        local = "仅检查消息，禁止发送。\n<workspace>/notes.md\n"
        self.template.write_text(local, encoding="utf-8-sig")
        output = self.root / "automation_prompt.generated.md"
        result = self.run_cli("build_automation_prompt.py", "--output", str(output))
        self.assertEqual(result.returncode, 0, result.stderr)
        prompt = output.read_text(encoding="utf-8")
        self.assertIn(local.replace("<workspace>", str(self.workspace)), prompt)
        self.assertNotIn("\ufeff", prompt)
        self.assertIn(RESUME_SWITCH, prompt)
        self.assertLess(prompt.index(RESUME_SWITCH), prompt.index("仅检查消息"))
        self.assertIn("separate approval", prompt)
        self.assertIn("platforms.zhaopin.enabled", prompt)
        self.assertIn(str(self.root / "user_profile.yaml"), prompt)
        self.assertEqual(self.template.read_text(encoding="utf-8-sig"), local)

    def test_legacy_send_rule_is_replaced_in_output_with_a_review_warning(self) -> None:
        local = LEGACY_RULE + "\nKeep this custom step."
        self.template.write_text(local, encoding="utf-8")
        result = self.run_cli("build_automation_prompt.py")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Keep this custom step.", result.stdout)
        self.assertNotIn(LEGACY_RULE, result.stdout)
        self.assertIn(RESUME_SWITCH, result.stdout)
        self.assertIn("v0.2", result.stderr)
        self.assertIn("review", result.stderr.lower())
        self.assertEqual(self.template.read_text(encoding="utf-8"), local)

    def test_cannot_overwrite_workspace_inputs_with_generated_prompt(self) -> None:
        for name in ("automation_prompt.md", "user_profile.yaml", "screening_rules.md", "applications.jsonl"):
            with self.subTest(name=name):
                source = self.root / name
                source.write_text("Preserve me.", encoding="utf-8")
                result = self.run_cli("build_automation_prompt.py", "--output", str(source))
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(source.read_text(encoding="utf-8"), "Preserve me.")


if __name__ == "__main__":
    unittest.main()
