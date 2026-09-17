# Zhaopin Workflow

## Login Check

Treat Zhaopin as logged in only when the page shows reliable account state such as:

- user name or personal-center entry
- resume-management entry
- message or application-history entry
- a job page with user-specific application controls

If login is missing, stop Zhaopin actions and ask the user to log in. Do not count the slot as executed.

## Job Application Flow

Zhaopin is commonly application-first rather than chat-first. Do not treat opening a job page or exposing an application button as a successful contact.

1. Prefer opening the job detail page.
2. Read title, company, location, salary, experience, education, and job description.
3. Apply the user's screening rules before acting.
4. Identify the main application control from the visible page. Labels can include `立即申请`, `投递简历`, or equivalent wording.
5. Before the action that submits an application, follow the active computer-use confirmation policy. An application represents the user to a third party and may transmit resume data.
6. If the site asks the user to select a resume, use only a configured local resume or an already configured online resume. Do not guess which resume variant to send.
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
- Do not upload a local resume merely because an upload control is present. Upload only when the user has authorized the specific resume and destination, or when an applicable confirmation policy permits it.
- If the site requires CAPTCHA, identity checks, or risk-control confirmation, stop and hand control to the user.

## Interaction Notes

- Page labels and layouts can vary between search results, job details, and application history. Base actions on the currently visible page rather than assuming one fixed label.
- Prefer the job-detail application control over list-level buttons so the selected job and submitted resume can be verified together.
- Do not retry a submission after an unknown outcome. Check application history or record `needs_review`.
- Store the canonical platform as `Zhaopin`; aliases such as `智联招聘` and `智联` are normalized by the local scripts.
