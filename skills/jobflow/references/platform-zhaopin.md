# Zhaopin Workflow

Skip Zhaopin and its targets unless `platforms.zhaopin.enabled` is explicitly true. A missing setting means disabled. Enabling the platform alone grants no permission to submit an application.

## Login Check

Treat Zhaopin as logged in only when the page shows reliable account state such as:

- user name or personal-center entry
- resume-management entry
- message or application-history entry
- a job page with user-specific application controls

If login is missing, stop Zhaopin actions and ask the user to log in. Do not count the slot as executed.

## Job Application Flow

An application can immediately share the user's resume. Opening a job page or seeing an application button does not count as a successful contact.

1. Open the job detail page. Check existing applications and the ledger first. Skip roles already applied to and never count a pre-existing success label as a new submission.
2. Read title, company, location, salary, experience, education, and job description.
3. Apply the user's screening rules before acting.
4. Identify the main application control from the visible page. Labels can include `立即申请`, `投递简历`, or equivalent wording.
5. Identify the configured local or online resume, destination and job. Ask the user if the variant or recipient is uncertain.
6. Obtain separate user approval for this job, destination and resume before uploading or submitting. Follow any additional computer-use confirmation requirements. The chat resume switch does not authorize applications.
7. Confirm a visible success state before writing to the ledger.
8. Record a confirmed initial application as `status: "resume_sent"` and `status_stage: "initial_application"`.

## Success Signals

Accept only an unambiguous post-action signal, for example:

- `投递成功`
- `申请成功`
- `已投递` or `已申请`
- the job appears in the user's application history with the matching company and title

Do not count a role when the page only shows an application button, a loading state, or an unconfirmed modal.

## Message and Resume Handling

- Review existing recruiter messages before new applications when the platform exposes a message center.
- Apply the shared recruiter-message rules to rejection, resume requests, and questions requiring user judgment.
- For a resume request in chat, follow [the shared authorization rules](message-rules.md). A disabled or missing `safety.send_resume_when_clearly_requested` requires user confirmation.
- If the site requires CAPTCHA, identity checks, or risk-control confirmation, stop and hand control to the user.

## Interaction Notes

- Page labels and layouts can vary between search results, job details, and application history. Base actions on the currently visible page rather than assuming one fixed label.
- Prefer the job-detail application control over list-level buttons so the selected job and submitted resume can be verified together.
- Do not retry a submission after an unknown outcome. Check application history or record `needs_review`.
- Store the canonical platform as `Zhaopin`; aliases such as `智联招聘` and `智联` are normalized by the local scripts.
