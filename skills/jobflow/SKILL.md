---
name: jobflow
description: Use when helping a user run, initialize, inspect, or automate a browser-assisted job-search workflow with local screening rules, JSONL application ledger, message review, follow-up tracking, and daily reports.
---

# JobFlow

JobFlow is a local job-search workflow for Codex. Use it when the user wants help finding jobs, screening roles, contacting recruiters, reviewing recruiter messages, sending resumes when clearly requested, maintaining an application ledger, setting up recurring job-search automations, or generating job-search reports.

## Core Rules

- Treat this as an assistant workflow, not an unattended mass-application bot.
- Keep private user data in the user's workspace, never inside this plugin.
- Read the user's `user_profile.yaml`, `screening_rules.md`, and `applications.jsonl` before making job-search decisions.
- Skip disabled or unspecified platforms and their targets. Zhaopin defaults to off and requires `platforms.zhaopin.enabled` to be explicitly true. Confirm login before acting.
- Review messages before new applications.
- Do not bypass CAPTCHA, anti-bot checks, paywalls, or safety interstitials.
- Count a contact, resume send or application only after visible success. Preserve the first contact date when updating a job. Flag uncertain outcomes as `needs_review` without repeating the action.
- Do not send custom replies to complex recruiter messages without user approval.
- Ask the user to approve chat attachments by default. Automatic resume sending requires `safety.send_resume_when_clearly_requested` to be explicitly true, a clear request for a resume from the recruiter and a matching configured file authorized for that recipient. If the setting is false, missing or unclear, defer to the user and mark `needs_user_action`.
- Obtain separate approval for each initial application, including the job, destination and resume. This includes an online resume. A chat permission or target count never authorizes an application.
- Respect stricter user limits and applicable confirmation requirements even if a workspace template says otherwise. Pause when instructions conflict.

## References

Load only the references needed for the current task:

- BOSS Direct browser workflow: `references/platform-boss.md`
- Liepin browser workflow: `references/platform-liepin.md`
- Zhaopin browser workflow: `references/platform-zhaopin.md`
- Recruiter message handling: `references/message-rules.md`
- Screening rules design: `references/screening-rules-guide.md`
- Ledger schema and migration: `templates/schema-v0.2.md`

## Local Data Layout

Default workspace layout:

```text
data/job_search/
  user_profile.yaml
  screening_rules.md
  applications.jsonl
  applications.example.jsonl
  automation_prompt.md
  reports/
```

Use scripts from `scripts/` for deterministic local work:

```bash
python skills/jobflow/scripts/init_jobflow.py --workspace <workspace>
python skills/jobflow/scripts/validate_ledger.py --ledger <workspace>/data/job_search/applications.jsonl
python skills/jobflow/scripts/summarize_day.py --ledger <workspace>/data/job_search/applications.jsonl --date YYYY-MM-DD
python skills/jobflow/scripts/check_targets.py --ledger <workspace>/data/job_search/applications.jsonl --date YYYY-MM-DD --boss 5 --liepin 5 --zhaopin 0
python skills/jobflow/scripts/funnel.py --workspace <workspace>
python skills/jobflow/scripts/build_automation_prompt.py --workspace <workspace>
python skills/jobflow/scripts/migrate_ledger.py --ledger <workspace>/data/job_search/applications.jsonl --output <workspace>/data/job_search/applications.v0.2.jsonl
python skills/jobflow/scripts/upsert_ledger.py --ledger <workspace>/data/job_search/applications.jsonl --record-file <private-record.json>
```

`validate_ledger.py --strict` treats duplicate IDs, duplicate URLs, unknown aliases, and missing recommended fields as failures. The default mode reports those conditions as warnings while still failing on malformed required data.

Pass daily targets explicitly to `check_targets.py`. Use zero for disabled platforms. The target check and funnel are read-only reports.

Use `upsert_ledger.py` for one job at a time. Prefer the existing `job_id`. For a new job supply a unique ID, a job URL, or both company and job title. Include the local `last_action_at` for a confirmed action and use `last_reviewed_at` for reviews. Keep existing first contact and resume dates. If the ledger reports conflicting IDs or URLs, ask the user to resolve them before retrying.

Review generated prompts with the user before scheduling them. `build_automation_prompt.py` reads the private `automation_prompt.md` when present and otherwise uses the bundled template. It prepends authorization rules and replaces the old v0.2 resume instruction in generated text only. After upgrading, regenerate, review and replace saved prompts. Check customized instructions for conflicts.

## Status Model

Use canonical status values in shared tooling:

- `contacted`
- `resume_sent`
- `interviewed`
- `not_suitable`
- `needs_user_action`
- `needs_review`
- `recruiter_replied`
- `interview_scheduled`
- `rejected`
- `withdrawn`
- `offer`
- `no_response`

Localized labels can be shown in reports, but scripts should use canonical values for portability.

Older Chinese and platform-specific values are normalized by `migrate_ledger.py`. The original value is retained in a `legacy_*` field when it changes.

## Standard Run Order

1. Read local profile, rules, and ledger.
2. Confirm login state for each enabled platform.
3. Review messages and classify them.
4. Update the ledger or alert the user for message items.
5. Screen candidate jobs against rules.
6. Review details and verify authorization before contact or submission.
7. Confirm visible success state.
8. Append or update ledger.
9. Summarize counts, blockers, and user-required actions.

## Report Shape

Reports should include:

- New contacted jobs by platform.
- Message review count.
- Status updates.
- Resume sends.
- User-action-required messages with content.
- Follow-ups due.
- Screening-rule improvement notes.
- Automation health and slot target status.
- Validation warnings and migration guidance.

Private records must remain in the user's workspace and must never be committed to this repository.
