from __future__ import annotations

import argparse
from datetime import date

from jobflow_common import (
    add_common_ledger_arg,
    due_rows,
    iso_day,
    job_snapshots,
    platform_counts,
    read_jsonl,
    resolve_ledger,
    normalize_status,
    today_rows,
    validate_rows,
)


def bullet(row: dict) -> str:
    title = row.get("job_title") or "Untitled"
    company = row.get("company") or "Unknown company"
    platform = row.get("platform") or "Unknown platform"
    status = row.get("status") or "unknown"
    return f"- [{platform}] {title} / {company} / {status}"


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate a Markdown JobFlow daily report.")
    add_common_ledger_arg(parser)
    parser.add_argument("--date", default=date.today().isoformat(), help="Report date YYYY-MM-DD.")
    args = parser.parse_args()

    ledger = resolve_ledger(args)
    rows, errors = read_jsonl(ledger)
    if errors:
        print(f"# JobFlow Daily Report - {args.date}\n")
        print("Ledger parse errors:")
        for error in errors:
            print(f"- line {error['line']}: {error['error']}")
        return 1

    jobs = list(job_snapshots(rows))
    todays = today_rows(jobs, args.date)
    contacted = [row for row in jobs if iso_day(row.get("contacted_at")) == args.date]
    reviewed = [row for row in todays if iso_day(row.get("contacted_at")) != args.date]
    due = due_rows(jobs, args.date)
    resumes = sum(iso_day(row.get("resume_sent_at")) == args.date for row in todays)
    counts = platform_counts(contacted)
    needs_user = [row for row in todays if normalize_status(row.get("status")) == "needs_user_action"]
    validation = validate_rows(rows)

    print(f"# JobFlow Daily Report - {args.date}\n")
    print("## Summary\n")
    print(f"- BOSS contacted: {counts.get('BOSS', 0)}")
    print(f"- Liepin contacted: {counts.get('Liepin', 0)}")
    print(f"- Zhaopin contacted/applications: {counts.get('Zhaopin', 0)}")
    print(f"- Total contacted: {len(contacted)}")
    print(f"- Status updates: {len(reviewed)}")
    print(f"- Resumes sent: {resumes}")
    print(f"- Needs user action: {len(needs_user)}")

    print("\n## New Contacts\n")
    if contacted:
        for row in contacted:
            print(bullet(row))
    else:
        print("- None")

    print("\n## Message Review\n")
    if reviewed:
        for row in reviewed:
            print(bullet(row))
    else:
        print("- None")

    print("\n## Automation Health\n")
    print(f"- Ledger validation errors: {len(validation['errors'])}")
    print(f"- Ledger warnings: {len(validation['warnings'])}")
    print(f"- Follow-ups due: {len(due)}")

    print("\n## Notes\n")
    if validation["errors"]:
        print("- Resolve ledger validation errors before enabling recurring automation.")
    elif validation["warnings"]:
        print("- Review ledger warnings; run migrate_ledger.py before strict validation.")
    else:
        print("- None")

    print("\n## Follow-Ups Due\n")
    if due:
        for row in due:
            print(bullet(row))
    else:
        print("- None")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
