#!/usr/bin/env python3
"""
Bulk-import meeting transcripts from a CSV into datasets/meetings/.

Expected CSV columns (names flexible; first row = header):
  - date (YYYY-MM-DD)
  - customer (company name)
  - type (sales|product|customersuccess|onboarding|strategy|ops|general)
  - participants (comma-separated names, optional)
  - summary (optional, goes in AI Summary)
  - transcript (required, goes in Full Transcript)
  - title (optional, used in filename; default: meeting)

Usage:
  python scripts/import_meetings_from_csv.py path/to/meetings.csv

Output:
  datasets/meetings/Customers/{customer}/YYYY/YYYY-MM-DD_{slug}.md

Install: no extra deps (stdlib only). CSV column names are case-insensitive.
"""

import csv
import os
import re
import sys
from pathlib import Path

# Project root: parent of scripts/
ROOT = Path(__file__).resolve().parent.parent
MEETINGS_ROOT = ROOT / "datasets" / "meetings" / "Customers"


def slug(s: str) -> str:
    """Safe filename slug from title or date."""
    s = (s or "meeting").strip()
    s = re.sub(r"[^\w\s-]", "", s)
    s = re.sub(r"[-\s]+", "-", s)
    return s[:50] or "meeting"


def normalize_cols(row: dict) -> dict:
    """Normalize keys to lower case for flexible CSV headers."""
    return {k.strip().lower(): v.strip() if isinstance(v, str) else v for k, v in row.items()}


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        print("\nUsage: python scripts/import_meetings_from_csv.py <path/to/meetings.csv>")
        sys.exit(1)

    csv_path = Path(sys.argv[1])
    if not csv_path.exists():
        print(f"File not found: {csv_path}")
        sys.exit(1)

    created = 0
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            r = normalize_cols(row)
            date_str = (r.get("date") or "").strip()
            customer = (r.get("customer") or "Unknown").strip()
            meeting_type = (r.get("type") or "general").strip().lower()
            participants_str = (r.get("participants") or "").strip()
            summary = (r.get("summary") or "").strip()
            transcript = (r.get("transcript") or "").strip()
            title = (r.get("title") or "meeting").strip()

            if not date_str or not transcript:
                print(f"Skipping row (missing date or transcript): {list(r.keys())}")
                continue

            # Parse YYYY-MM-DD
            try:
                yyyy = date_str[:4]
                if len(date_str) >= 10:
                    date_display = date_str[:10]
                else:
                    date_display = date_str
            except Exception:
                date_display = date_str
                yyyy = "2025"

            participants = [p.strip() for p in participants_str.split(",") if p.strip()]
            participants_yaml = "[" + ", ".join(f'"{p}"' for p in participants) + "]" if participants else "[]"

            dir_path = MEETINGS_ROOT / customer.replace("/", "-") / yyyy
            dir_path.mkdir(parents=True, exist_ok=True)

            file_slug = slug(title) if title else "meeting"
            filename = f"{date_display}_{file_slug}.md"
            out_path = dir_path / filename

            body = f'''---
date: "{date_display}"
type: "{meeting_type}"
customer: "{customer}"
participants: {participants_yaml}
---

## ⬇️ AI Summary

{summary or "(No summary provided)"}

## ⬇️ Action Items

- [ ] (Add action items if needed)

## ⬇️ Full Transcript

{transcript}
'''

            out_path.write_text(body, encoding="utf-8")
            created += 1
            print(f"Wrote {out_path.relative_to(ROOT)}")

    print(f"\nCreated {created} meeting file(s).")
    if created == 0:
        print("Check your CSV has columns: date, customer, transcript (and optionally type, participants, summary, title).")


if __name__ == "__main__":
    main()
