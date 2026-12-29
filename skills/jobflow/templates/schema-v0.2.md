# JobFlow ledger schema 2

JobFlow v0.3.0 reads existing v0.2 ledgers. No bulk rewrite is required.

`applications.jsonl` is a local, user-owned file. It must stay outside the public repository.

## Required fields

- `platform`: canonical platform name such as `BOSS`, `Liepin`, or `Zhaopin`.
- `status`: canonical workflow status.

The migration tool also adds:

- `job_id` when the row has a job URL or both company and job title. Generated IDs begin with `job-`. Existing IDs are preserved. Older rows with too little identifying data stay separate until you assign an ID.
- `schema_version`: `2`.
- `contacted_at` when a confirmed first contact or application can be dated.
- `resume_sent_at` when a resume send can be dated.

## Dates and milestones

Use ISO dates or timestamps in the workspace's local time. Include `last_action_at` for a confirmed action and use `last_reviewed_at` for a review. A review alone never dates a contact or send.

For older rows without explicit dates, `contacted` and `resume_sent` can use the action date. Later interview and offer dates do not establish the day of first contact. A pending, declined or closed status alone cannot prove an application was sent. Check old dates against your records if an earlier version already filled them incorrectly.

`upsert_ledger.py` retains the first known contact and resume send dates across later updates. When correcting these dates, supply the relevant field explicitly. It also maintains an optional `jobflow_milestones` array of reached stages. Values include `contacted`, `resume_sent`, `recruiter_replied`, `interviewed` and `offer`. The cumulative funnel includes confirmed stages without dates and treats scheduled interviews as replies and offers as completed interviews.

Reports count one job per ID or matching URL on the same platform. A job contributes at most one first contact and one first resume send. Reports show the latest known status. Older ledgers may lack earlier stages or message history.

## Recommended fields

`job_title`, `company`, `recruiter`, `location`, `salary`, `job_url`, `status_stage`, `last_action_at`, `last_reviewed_at`, `next_follow_up_at`, `source_slot`, and `notes` are recommended but may be absent in older records.

## Compatibility

The migration keeps unknown fields and preserves changed legacy values in `legacy_platform` or `legacy_status`. Known aliases include:

- `BOSS直聘` -> `BOSS`
- `猎聘` -> `Liepin`
- `智联招聘` / `智联` -> `Zhaopin`
- `已打招呼` -> `contacted`
- `已发简历` -> `resume_sent`
- `不合适` -> `not_suitable`
- `需用户处理` -> `needs_user_action`

Unknown statuses and platforms become warnings. They are not silently deleted or rewritten.

For Zhaopin's initial job-application flow, use `status: "resume_sent"` with
`status_stage: "initial_application"` only after the page visibly confirms that
the application or resume submission succeeded.

## Migration and updates

Create a new migrated file, leaving the source untouched:

```text
python skills/jobflow/scripts/migrate_ledger.py \
  --ledger <private-workspace>/data/job_search/applications.jsonl \
  --output <private-workspace>/data/job_search/applications.v0.2.jsonl
```

Use `upsert_ledger.py` to append or update a record. Supply a unique `job_id`, a `job_url`, or both `company` and `job_title`. Include the original ID when editing a job. A partial update keeps omitted fields. Resolve ambiguous IDs and URLs before retrying a rejected update. The command replaces one local file atomically. Run one writer at a time.
