from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from jobflow_common import (
    identity_keys, milestone_flags, normalize_platform, normalize_row, read_jsonl, validate_rows,
)


def write_rows_atomically(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")))
            handle.write("\n")
    temporary.replace(path)


def main() -> int:
    parser = argparse.ArgumentParser(description="Append or update one normalized JobFlow ledger record.")
    parser.add_argument("--ledger", required=True, help="Path to applications.jsonl.")
    parser.add_argument("--record-file", required=True, help="Path to a JSON object containing one record.")
    args = parser.parse_args()

    ledger = Path(args.ledger).expanduser().resolve()
    record_file = Path(args.record_file).expanduser().resolve()
    rows, errors = read_jsonl(ledger) if ledger.exists() else ([], [])
    if errors:
        print(json.dumps({"ok": False, "errors": errors}, ensure_ascii=False, indent=2))
        return 1

    try:
        value = json.loads(record_file.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"Unable to read record file: {exc}", file=sys.stderr)
        return 1
    if not isinstance(value, dict):
        print("Record file must contain one JSON object.", file=sys.stderr)
        return 2

    keys = set(identity_keys(value))
    if not keys:
        print("Supply a job_id, a job_url, or both company and job_title.", file=sys.stderr)
        return 2
    matches = [i for i, row in enumerate(rows) if keys.intersection(identity_keys(row))]
    if len(matches) > 1:
        print("Multiple jobs match this ID or URL. Resolve duplicate records first.", file=sys.stderr)
        return 1

    # Normalize the old record first so new action dates cannot erase earlier milestones.
    old = normalize_row(rows[matches[0]]) if matches else {}
    merged = {**old, **value}
    if old:
        supplied_id = str(value.get("job_id") or "").strip()
        if (supplied_id and supplied_id != old["job_id"]) or (
            normalize_platform(merged["platform"]) != old["platform"]
        ):
            print("Job ID or platform conflicts with the existing record.", file=sys.stderr)
            return 1
        merged["job_id"] = old["job_id"]
        for field in ("contacted_at", "resume_sent_at"):
            if old.get(field) and not value.get(field):
                merged[field] = old[field]
    # Only the incoming action can date a newly reached stage.
    if "last_action_at" not in value:
        merged.pop("last_action_at", None)
    incoming = normalize_row(merged)
    if "last_action_at" in old:
        incoming.setdefault("last_action_at", old["last_action_at"])
    errors = validate_rows([incoming])["errors"]
    if errors:
        print(json.dumps({"ok": False, "errors": errors}, ensure_ascii=False, indent=2))
        return 1
    # Partial edits can supply a URL without its platform. Check the completed identity too.
    added_keys = set(identity_keys(incoming)) - keys
    if added_keys and any(
        added_keys.intersection(identity_keys(row)) for i, row in enumerate(rows) if i not in matches
    ):
        print("The updated job conflicts with another record.", file=sys.stderr)
        return 1
    incoming["jobflow_milestones"] = sorted(milestone_flags(old) | milestone_flags(incoming))
    if matches:
        rows[matches[0]] = incoming
    else:
        rows.append(incoming)

    write_rows_atomically(ledger, rows)
    result = {"ok": True, "action": "updated" if matches else "appended", "job_id": incoming["job_id"]}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
