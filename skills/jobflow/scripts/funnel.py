from __future__ import annotations

import argparse
import sys
from typing import Any

from jobflow_common import (
    add_common_ledger_arg,
    iter_job_groups,
    milestone_flags,
    read_jsonl,
    resolve_ledger,
    validate_rows,
    write_json,
)


STAGES = {
    "recruiter_replied": "Recruiter replies",
    "interviewed": "Completed interviews",
    "offer": "Offers",
}


def funnel_counts(rows: list[dict[str, Any]]) -> dict[str, int]:
    """Count each confirmed job once per milestone across its full history."""
    counts = dict.fromkeys(("contacted", *STAGES), 0)
    for group in iter_job_groups(rows):
        flags = {flag for row in group for flag in milestone_flags(row)}
        if "contacted" not in flags:
            continue
        for stage in flags.intersection(counts):
            counts[stage] += 1
    return counts


def main() -> int:
    parser = argparse.ArgumentParser(description="Report cumulative JobFlow conversion rates by unique job.")
    add_common_ledger_arg(parser)
    parser.add_argument("--json", action="store_true", help="Output counts and percentages as JSON.")
    args = parser.parse_args()

    rows, errors = read_jsonl(resolve_ledger(args))
    if not errors:
        errors = validate_rows(rows)["errors"]
    if errors:
        if args.json:
            write_json({"ok": False, "errors": errors})
        else:
            for error in errors:
                line = f" on line {error['line']}" if error.get("line") else ""
                field = f" ({error['field']})" if error.get("field") else ""
                print(f"Ledger error{line}: {error['error']}{field}", file=sys.stderr)
        return 1

    counts = funnel_counts(rows)
    total = counts["contacted"]
    rates = {stage: round(100 * counts[stage] / total, 2) if total else 0.0 for stage in STAGES}
    if args.json:
        write_json({"ok": True, "counts": counts, "rates_pct": rates})
        return 0

    print("# JobFlow Funnel\n")
    print(f"Unique jobs contacted or applied to across the full ledger: **{total}**\n")
    print("| Stage | Jobs | % of contacted jobs |")
    print("| --- | ---: | ---: |")
    for stage, label in STAGES.items():
        print(f"| {label} | {counts[stage]} | {rates[stage]:.2f}% |")
    print("\nSending a resume alone does not imply a reply. Scheduled and completed interviews count as replies.")
    print("An offer implies a completed interview. Each job counts once per stage, even if its status changed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
