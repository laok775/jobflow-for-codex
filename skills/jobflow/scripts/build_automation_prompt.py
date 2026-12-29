from __future__ import annotations

import argparse
import sys
from pathlib import Path

from jobflow_common import job_search_dir, template_dir


# Keep these rules outside editable templates, including those copied by older installs.
AUTHORIZATION_RULES = """# JobFlow authorization rules

These rules take precedence over the workflow below. Respect stricter user limits and all applicable confirmation requirements. Stop and ask the user if instructions conflict.

- Read the current `user_profile.yaml` before each run. Skip disabled or unspecified platforms and their targets. Zhaopin requires `platforms.zhaopin.enabled` to be explicitly true.
- Request user confirmation by default. Automatic resume sends in chat require `safety.send_resume_when_clearly_requested` to be the boolean `true`, an explicit request for a resume from the recruiter, and a matching configured resume authorized for that recipient. If the setting is false, missing or unclear, do not send automatically. Flag `needs_user_action` for any missing permission, ambiguous request or request for other materials.
- Initial applications require separate approval for the job, destination and resume, including an online resume. Platform settings, targets and chat permissions grant no application authority.
- Never bypass platform safety checks. Verify visible success before recording a send or application.

## Workflow

"""

LEGACY_RESUME_RULE = (
    "If a recruiter clearly requests a resume and a matching resume path is configured, "
    "send the resume through the platform when possible and update status to `resume_sent`."
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build a JobFlow automation prompt for review.")
    parser.add_argument("--workspace", default=".", help="Workspace root.")
    parser.add_argument("--output", default="", help="Optional output file.")
    args = parser.parse_args()

    workspace = Path(args.workspace).expanduser().resolve()
    root = job_search_dir(workspace)
    files = {
        "Profile": root / "user_profile.yaml",
        "Screening rules": root / "screening_rules.md",
        "Ledger": root / "applications.jsonl",
    }
    local = root / "automation_prompt.md"
    bundled = template_dir() / "automation_prompt.md"
    source = local if local.exists() else bundled
    template = source.read_text(encoding="utf-8-sig")
    if LEGACY_RESUME_RULE in template:
        template = template.replace(
            LEGACY_RESUME_RULE,
            "Apply the authorization rules above to resume requests. Record `resume_sent` only after visible success.",
        )
        print(
            "Warning: replaced the v0.2 resume rule in the generated prompt only. "
            "Review the result before replacing any scheduled prompt.",
            file=sys.stderr,
        )
    prompt = AUTHORIZATION_RULES + template.replace("<workspace>", str(workspace))
    prompt += "\n\n## Workspace files\n\n"
    prompt += "".join(f"- {label}: {path}\n" for label, path in files.items())

    if args.output:
        output = Path(args.output).expanduser().resolve()
        for path in (local, bundled, *files.values()):
            if output == path.resolve() or (output.exists() and path.exists() and output.samefile(path)):
                parser.error("--output must be separate from the templates and workspace inputs")
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(prompt, encoding="utf-8")
        print(f"Wrote automation prompt: {output}")
    else:
        print(prompt)


if __name__ == "__main__":
    main()
