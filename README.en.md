<div align="center">

# JobFlow for Codex

A local Codex workflow for job screening, recruiter messages, application ledgers, and daily reports.

`v0.3.0` adds Zhaopin, an application funnel, and custom prompts. It also fixes cross-day counts and clarifies resume permissions.

[简体中文](README.md) | [English](README.en.md)

[![Codex Workflow](https://img.shields.io/badge/Codex-Workflow-111827)](skills/jobflow/SKILL.md)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB)](#prerequisites)
[![Windows Tested](https://img.shields.io/badge/Windows-tested-0078D4)](#compatibility)
[![License MIT](https://img.shields.io/badge/License-MIT-3DA639)](LICENSE)

</div>

---

## Quick start

Use Codex to screen jobs, review recruiter messages, and follow up on BOSS Direct, Liepin, and Zhaopin. You can run reports and analyze your application funnel locally without signing in to any recruiting site.

### Prerequisites

Install Git, Codex, and Python 3.10 or newer. The scripts use only the standard library. Substitute `python3` or `py` for `python` if needed. To work on a recruiting site, sign in through your browser first.

### 1. Download and initialize

Run these commands in a private folder to keep code and personal data in separate, adjacent directories.

```bash
git clone https://github.com/laok775/jobflow-for-codex.git
cd jobflow-for-codex
python skills/jobflow/scripts/init_jobflow.py --workspace ../my-job-search
```

Run all subsequent commands from the repository root. In `../my-job-search/data/job_search/`, edit these two files.

| File | What to enter |
| --- | --- |
| `user_profile.yaml` | Roles, cities, enabled platforms, time zone, and resume paths |
| `screening_rules.md` | Priorities, exclusions, and decisions you want to review |

The ledger `applications.jsonl` starts empty. Sample records live separately in `applications.example.jsonl`. Running the same initialization command again skips existing files.

### 2. Try it in Codex

Open the parent folder containing both directories in Codex and try this prompt.

> Read `jobflow-for-codex/skills/jobflow/SKILL.md`. Run scripts from `jobflow-for-codex` with `../my-job-search` as my private workspace. Work locally. Validate the ledger, list follow-ups due today, and show me the daily report and cumulative funnel. Do not open recruiting sites, send messages, or submit applications.

A new workspace should show zero contacts. When you are ready, ask Codex to review recruiter messages, shortlist jobs with reasons, and wait for your confirmation before acting.

## Upgrading from v0.2

For a Git clone tracking `main`, run the following from the repository root. Substitute your existing workspace path.

```bash
git pull --ff-only
python skills/jobflow/scripts/init_jobflow.py --workspace ../my-job-search
python skills/jobflow/scripts/validate_ledger.py --workspace ../my-job-search
```

- Keep using your current ledger. Avoid `--force` during upgrades because it resets your configuration and ledger. Add any new settings manually from the [sample profile](skills/jobflow/templates/user_profile.example.yaml).
- [Regenerate, review, and replace the prompt](#customize-scheduling-prompts) in each existing scheduled task. Updating the code leaves saved tasks unchanged.

## What's new in v0.3.0

### Zhaopin and resume permissions

Zhaopin is off by default, including when the setting is absent. To enable it, edit or add `zhaopin` under the existing `platforms` key in `user_profile.yaml`. Keep your other platforms. This example raises the target per execution slot from 0 to 2.

```yaml
platforms:
  zhaopin:
    enabled: true
    per_slot_target: 2
```

- **Applying for a job** requires separate approval for the role, recipient, and resume, including an online resume. Record a Zhaopin application as `resume_sent` with `status_stage: initial_application` only after the site confirms success.
- **Sending a resume in chat** depends on `safety.send_resume_when_clearly_requested`. The default is `false`. If disabled or missing, ask the user to confirm. When enabled, the recruiter must explicitly request a resume, the configured file must match, and user authorization and platform requirements still apply. This setting grants no permission to apply for jobs.
- **Your input is required** for login, CAPTCHA, platform safety checks, contact details, salary, and interview scheduling. Review uncertain outcomes before retrying.

### Daily reports, targets, and application funnel

```bash
python skills/jobflow/scripts/summarize_day.py --workspace ../my-job-search
python skills/jobflow/scripts/check_targets.py --workspace ../my-job-search --boss 5 --liepin 5 --zhaopin 0
python skills/jobflow/scripts/funnel.py --workspace ../my-job-search
python skills/jobflow/scripts/funnel.py --ledger ../my-job-search/data/job_search/applications.jsonl --json
```

Reports and target checks default to today. Add `--date 2026-12-01` to specify a date. The target checker uses **daily targets** from the command line. Zhaopin defaults to 0. For a daily goal of two Zhaopin applications, pass `--zhaopin 2`. This flag only affects reporting.

Sending a resume the day after first contact preserves the original contact date. Records sharing a job ID or a job URL on the same platform count once. A pending action alone does not count as confirmed contact. Historical reports also avoid negative status update counts.

Each funnel rate uses the number of unique jobs with confirmed contact or application across the entire ledger. For example, 20 contacts with 6 replies, 3 completed interviews, and 1 offer yield rates of **30%, 15%, and 5%**. A scheduled interview implies a reply. An offer implies a completed interview. Sending a resume alone does not imply a reply.

When updating with `upsert_ledger.py`, `jobflow_milestones` preserves stages reached and `resume_sent_at` records the send date. Older records containing only the latest status can undercount past stages. Overwritten first-contact dates cannot be restored automatically.

### Customize scheduling prompts

The generator prefers `data/job_search/automation_prompt.md` in your workspace and falls back to the bundled template if missing. Edit your workspace copy and generate the prompt in a separate file.

```bash
python skills/jobflow/scripts/build_automation_prompt.py --workspace ../my-job-search --output ../my-job-search/data/job_search/automation_prompt.generated.md
```

The generator puts authorization rules first. If it recognizes the default v0.2 instruction to send a resume automatically, it warns you and replaces that sentence in the output only. Check the workspace, schedule, platforms, targets, and resume permissions. Remove conflicting instructions from custom templates, then use the reviewed prompt in your Codex scheduled task. Running this script only generates the prompt.

## Ledger maintenance

The [ledger schema](skills/jobflow/templates/schema-v0.2.md) covers platform and status aliases. Use `--strict` to fail validation on warnings, including duplicate IDs or URLs, unknown values, and missing recommended fields.

```bash
python skills/jobflow/scripts/validate_ledger.py --workspace ../my-job-search --strict
python skills/jobflow/scripts/migrate_ledger.py --ledger ../my-job-search/data/job_search/applications.jsonl --output ../my-job-search/data/job_search/applications.migrated.jsonl
```

Migration writes a separate file. Verify it and back up the original before replacing the ledger.

To add or update one record, prepare a single JSON object in `record.json` in the workspace. For a new role, supply `platform` and `status`, plus either `job_id`, `job_url`, or both `company` and `job_title`. Include the original `job_id` when updating an existing role. You can keep using your existing ledger.

```bash
python skills/jobflow/scripts/upsert_ledger.py --ledger ../my-job-search/data/job_search/applications.jsonl --record-file ../my-job-search/record.json
```

See [SKILL.md](skills/jobflow/SKILL.md) for the status list and [platform references](skills/jobflow/references/) for message handling and screening rules.

## Privacy

- Keep real jobs, employers, recruiter messages, contact details, resumes, resume paths, and ledgers in your private workspace. Never commit account information, cookies, sessions, or generated files containing private paths.
- Ledger migration and updates operate on the local files you specify. Applications and attachments sent through a platform share information with the recipient.
- Keep the public repository limited to generic code, documentation, templates, fictional examples, and [local tests](tests/). Check the [release checklist](RELEASE_CHECKLIST.md) before contributing.

## Compatibility

Local Codex workflows have been tested on Windows. Other operating systems and browser setups require separate verification. Changes to recruiting sites or their policies may require updates to platform instructions.

## Acknowledgements

- Thanks to OpenAI Codex for enabling local agent workflows.
- Thanks to the [Linux.do](https://linux.do/) community for discussion, feedback, and support.
- Thanks to sommus-genius for contributing Zhaopin support in [PR #1](https://github.com/laok775/jobflow-for-codex/pull/1).
- Thanks to job platforms such as BOSS Direct, Liepin, and Zhaopin for providing job-search and recruiter communication services.
- The README presentation style is inspired by open-source projects such as [CoCo Downloader](https://github.com/markcxx/coco-downloader).

## Disclaimer

1. This project is for personal job-search productivity, learning, and technical research only. Do not use it to bypass platform restrictions or submit applications in bulk.
2. Users are responsible for following local laws, platform terms of service, and account safety rules.
3. This project does not bypass CAPTCHA, login, risk controls, safety confirmations, or platform restrictions.
4. This project does not guarantee screening accuracy, message classification accuracy, application outcomes, or interview opportunities.
5. Users should review automation prompts, screening rules, message handling results, and resume content before relying on them.
6. This project is not officially affiliated with, authorized by, or endorsed by BOSS Direct, Liepin, Zhaopin, OpenAI, or other third-party platforms or companies.
7. If any project content affects your rights, please contact the maintainers through GitHub Issues.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE).
