JobFlow automation has started. First read the current local date and time in the user's timezone from `user_profile.yaml`.

Read:

- `<workspace>/data/job_search/user_profile.yaml`
- `<workspace>/data/job_search/screening_rules.md`
- `<workspace>/data/job_search/applications.jsonl`

Before making decisions, run the local ledger validation command. Treat validation errors as blockers and review warnings before enabling recurring automation.

Use only explicitly enabled platforms. Treat missing settings as disabled. Skip Zhaopin and its targets unless `platforms.zhaopin.enabled` is true. Always respect stricter user limits and applicable confirmations.

If the current local minute is 00 and the current local hour is configured in `automation.execution_hours_local`, run the execution slot:

1. Confirm login state for every enabled platform.
2. Only process platforms confirmed logged in.
3. Review recruiter messages before new applications.
4. If a recruiter clearly says the user is not suitable, update ledger status to `not_suitable`.
5. Ask for user confirmation by default. In chat, automatic resume sending requires `safety.send_resume_when_clearly_requested` to be explicitly true, a clear request for a resume, and a matching configured file authorized for that recipient. If permission is missing, disabled or unclear, or if the request is for other materials, pause and flag `needs_user_action`. Record `resume_sent` only after visible success.
6. If a recruiter asks for phone, WeChat, interview time, salary details, availability, relocation, or any complex question, do not reply automatically. Notify the user with the message content.
7. Screen jobs against `screening_rules.md`.
8. Use per-slot targets only for authorized outreach. Before submitting an initial application, obtain separate approval for that job, destination and resume, including any online resume. Chat permissions never authorize applications.
9. Use `upsert_ledger.py` to write or update a ledger row only after visible platform success state.
10. Report login state, message review count, status updates, resumes sent, user-action messages, per-platform contacted counts, and blockers.

If the current local minute is configured in `automation.inspection_minutes`, run the inspection slot:

1. Read the ledger.
2. Check cumulative targets for enabled platforms only. Use a zero target for disabled platforms.
3. Notify the user immediately if a platform is short or blocked.
4. Do not apply, send resumes, or reply to messages during inspection.

Never bypass CAPTCHA, anti-bot controls, paywalls, or platform safety checks.
