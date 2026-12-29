# JobFlow release checklist

Run these checks from the repository root. Use only fictional application records. No recruiting site or real resume is needed.

## Privacy

```bash
git status --short
git ls-files
git diff --check
git diff --cached --check
git grep -n -i -I -E 'password|token|secret|cookie|session|credential|authorization|bearer|api[_-]?key|resume|简历|[A-Za-z]:[/\\]Users|/Users/|/home/|applications\.jsonl|user_profile\.yaml'
```

- [ ] Review matches and untracked files. Documentation, tests, and fictional templates may contain these terms.
- [ ] Exclude resumes, personal profiles, real ledgers, company and recruiter details, messages, contact information, and private paths.
- [ ] Exclude account details, cookies, sessions, credentials, generated prompts, reports, and backups.
- [ ] Inspect the files staged for publication and any separately packaged assets.

## Local validation

Run the test suite with Python 3.10, 3.11, and 3.12. Use a fresh sibling directory for the smoke test. If `../jobflow-release-check` already exists, substitute an unused directory throughout.

```bash
python -m json.tool .codex-plugin/plugin.json
python -m compileall -q skills/jobflow/scripts tests
python -m unittest discover -s tests -v
python skills/jobflow/scripts/init_jobflow.py --workspace ../jobflow-release-check
python skills/jobflow/scripts/validate_ledger.py --workspace ../jobflow-release-check --strict
python skills/jobflow/scripts/summarize_day.py --workspace ../jobflow-release-check --date 2026-01-01
python skills/jobflow/scripts/funnel.py --workspace ../jobflow-release-check
python skills/jobflow/scripts/check_targets.py --ledger ../jobflow-release-check/data/job_search/applications.example.jsonl --date 2026-01-01 --boss 1 --liepin 0 --zhaopin 1
python skills/jobflow/scripts/funnel.py --ledger ../jobflow-release-check/data/job_search/applications.example.jsonl --json
python skills/jobflow/scripts/build_automation_prompt.py --workspace ../jobflow-release-check
```

- [ ] A new workspace has a valid empty ledger. The daily report and funnel show zero contacts.
- [ ] The example ledger meets the specified targets with one BOSS contact, one Zhaopin application, and no confirmed Liepin contact. The funnel shows two unique contacts.
- [ ] The default profile disables Zhaopin, sets its target to zero, and disables automatic resume attachments.
- [ ] The generated prompt distinguishes chat attachments from applications, respects stricter user limits, and requires visible confirmation of success.
- [ ] Check upgrade behavior with a fictional v0.2 workspace. Reinitialization preserves files. The new prompt includes local edits and warns about the old default resume instruction when present.

## Publication

- [ ] Match the plugin version, both READMEs, release notes, and tag. Review the final diff and test results for the commit being released.
- [ ] Explain the opt-in settings and remind existing users to regenerate, review, and replace their scheduled prompts. State any limits on inferring historical milestones.
- [ ] Verify the public tag points to the tested commit and the release page links to the correct source archive.
