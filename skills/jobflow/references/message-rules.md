# Recruiter Message Rules

Review recruiter messages before new applications.

## Auto-Update to `not_suitable`

If the recruiter clearly says the candidate is not suitable, update the ledger status to `not_suitable`.

Common signals:

- not suitable
- not a match
- temporarily not considering
- experience does not fit
- resume does not fit
- position requirements do not match

Set `status_stage` when clear:

- `after_initial_chat`
- `after_resume`
- `after_interview`

## Resume requests in chat

Default to user confirmation. Only send a resume automatically when all conditions hold.

- The current profile sets `safety.send_resume_when_clearly_requested` to the boolean `true`.
- The recruiter explicitly asks for a resume in this conversation.
- The user authorized the matching configured file for this recipient and role.
- The platform supports the attachment, all required confirmations have been obtained, and no safety check blocks sending.

If the switch is false, missing or unclear, ask the user before sending. Requests for a portfolio, generic attachments or additional materials also need user review. Flag unresolved requests as `needs_user_action`.

Treat initial job applications separately. Obtain approval for the specific job, destination and resume before submitting. The chat switch never authorizes an application.

Record `resume_sent` only after visible success. For an uncertain outcome, mark `needs_review` and check the conversation before any retry.

## Notify User

Do not auto-reply. Notify the user with message content when the recruiter asks about:

- phone number
- WeChat
- interview time
- salary expectation or negotiation
- availability or start date
- relocation
- custom questions
- ambiguous requests
- anything requiring judgment

Use status `needs_user_action` when the message requires the user.

## Failed Message Handling

If a message is visible but the corresponding conversation cannot be opened:

- do not claim it was handled
- record `needs_review` or `needs_user_action`
- include recruiter, company, timestamp, and visible message content when available
