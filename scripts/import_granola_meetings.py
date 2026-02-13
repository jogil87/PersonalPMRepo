#!/usr/bin/env python3
"""
Import Granola notes into datasets/meetings/ as meeting markdown files.

Supports:
  1. Simple JSON array: [{"date", "customer", "type", "participants", "transcript", ...}, ...]
  2. Granola-style cache: object with "documents" / "notes" / "items" array (best-effort parse)

Required per meeting: date (YYYY-MM-DD), customer (or company), transcript (or content/body).
Optional: type, participants, summary, granola_url, granola_folder, meeting_note_id, title.

Usage:
  python scripts/import_granola_meetings.py path/to/export.json
  python scripts/import_granola_meetings.py ~/Library/Application\ Support/Granola/cache-v3.json

Output:
  datasets/meetings/Customers/{customer}/YYYY/YYYY-MM-DD_{slug}.md
  or
  datasets/meetings/Internal/{function}/YYYY/YYYY-MM-DD_{slug}.md

If type looks internal (e.g. "product", "strategy"), file goes under Internal/{Type}/YYYY/.
Otherwise under Customers/{customer}/YYYY/.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MEETINGS_ROOT = ROOT / "datasets" / "meetings"

# Meeting types that go under Internal/ not Customers/
INTERNAL_TYPES = {"product", "strategy", "ops", "internal", "marketing"}


def slug(s: str, max_len: int = 40) -> str:
    s = (s or "meeting").strip()
    s = re.sub(r"[^\w\s-]", "", s)
    s = re.sub(r"[-\s]+", "-", s).strip("-")
    return (s[:max_len] or "meeting").lower()


def norm_date(d: str) -> str:
    """Return YYYY-MM-DD."""
    if not d:
        return ""
    d = str(d).strip()
    # Already YYYY-MM-DD
    if re.match(r"^\d{4}-\d{2}-\d{2}", d):
        return d[:10]
    # ISO with T
    if "T" in d:
        return d.split("T")[0][:10]
    # Try MM/DD/YYYY or DD-MM-YYYY
    parts = re.split(r"[/\-]", d)
    if len(parts) == 3:
        if len(parts[0]) == 4 and len(parts[2]) <= 2:  # YYYY-MM-DD
            return d[:10]
        if len(parts[2]) == 4:  # MM/DD/YYYY or DD-MM-YYYY
            try:
                y, m, day = int(parts[2]), int(parts[0]), int(parts[1])
                if m > 12:
                    m, day = day, m
                return f"{y:04d}-{m:02d}-{day:02d}"
            except ValueError:
                pass
    return d[:10] if len(d) >= 10 else d


def extract_meetings(data) -> list[dict]:
    """Get a list of meeting-like dicts from JSON root (array or cache object)."""
    meetings = []

    if isinstance(data, list):
        for item in data:
            if isinstance(item, dict):
                meetings.append(item)
        return meetings

    if not isinstance(data, dict):
        return meetings

    # Try common cache keys
    for key in ("documents", "notes", "items", "meetings", "entries"):
        arr = data.get(key)
        if isinstance(arr, list):
            for item in arr:
                if isinstance(item, dict):
                    meetings.append(item)
            if meetings:
                return meetings

    # Single document
    if data.get("date") or data.get("created_at") or data.get("transcript"):
        meetings.append(data)

    return meetings


def row_to_meeting(row: dict) -> dict | None:
    """Normalize a raw object into a meeting record with date, customer, type, participants, transcript, etc."""
    row = {k.lower().replace(" ", "_"): v for k, v in (row.items() or {}).items()}
    transcript = (
        row.get("transcript")
        or row.get("content")
        or row.get("body")
        or row.get("text")
        or row.get("markdown")
        or ""
    )
    if isinstance(transcript, list):
        transcript = "\n".join(str(x) for x in transcript)
    transcript = (transcript or "").strip()

    date_raw = (
        row.get("date")
        or row.get("created_at")
        or row.get("createdat")
        or row.get("start_date")
        or ""
    )
    date_str = norm_date(str(date_raw) if date_raw else "")
    if not date_str and not transcript:
        return None

    customer = (
        str(row.get("customer") or row.get("company") or row.get("account") or "Unknown")
        .strip()
        .replace("/", "-")
    )
    meeting_type = (
        str(row.get("type") or row.get("meeting_type") or "general").strip().lower()
    )
    participants = row.get("participants") or row.get("attendees") or []
    if isinstance(participants, str):
        participants = [p.strip() for p in participants.split(",") if p.strip()]
    summary = (
        str(row.get("summary") or row.get("ai_summary") or row.get("description") or "")
        .strip()
    )
    title = str(row.get("title") or row.get("name") or "").strip() or "meeting"
    granola_url = (row.get("granola_url") or row.get("url") or row.get("link") or "").strip()
    granola_folder = (row.get("granola_folder") or row.get("folder") or "").strip()
    meeting_note_id = (row.get("meeting_note_id") or row.get("id") or "").strip()

    return {
        "date": date_str or "2025-01-01",
        "customer": customer or "Unknown",
        "type": meeting_type or "general",
        "participants": participants if isinstance(participants, list) else [],
        "summary": summary,
        "transcript": transcript,
        "title": title,
        "granola_url": granola_url,
        "granola_folder": granola_folder,
        "meeting_note_id": meeting_note_id,
    }


def write_meeting(meeting: dict) -> Path | None:
    """Write one meeting to datasets/meetings/; return path or None."""
    date_str = meeting["date"]
    customer = meeting["customer"]
    meeting_type = meeting["type"]
    participants = meeting["participants"]
    summary = meeting["summary"]
    transcript = meeting["transcript"]
    title = meeting["title"]
    granola_url = meeting.get("granola_url") or ""
    granola_folder = meeting.get("granola_folder") or ""
    meeting_note_id = meeting.get("meeting_note_id") or ""

    yyyy = date_str[:4] if len(date_str) >= 4 else "2025"
    title_slug = slug(title)

    # Internal vs customer
    if meeting_type.lower() in INTERNAL_TYPES or customer.lower() in ("internal", "n/a", "unknown", ""):
        base = MEETINGS_ROOT / "Internal" / (meeting_type.title() or "Product") / yyyy
        customer = "Internal"
    else:
        base = MEETINGS_ROOT / "Customers" / customer / yyyy

    base.mkdir(parents=True, exist_ok=True)
    filename = f"{date_str}_{title_slug}.md"
    out_path = base / filename

    parts_yaml = "[" + ", ".join(f'"{p}"' for p in participants) + "]" if participants else "[]"

    frontmatter_lines = [
        '---',
        f'date: "{date_str}"',
        f'type: "{meeting_type}"',
        f'customer: "{customer}"',
        f'companies: ["{customer}"]',
        f'participants: {parts_yaml}',
    ]
    if granola_url:
        frontmatter_lines.append(f'granola_url: "{granola_url}"')
    if granola_folder:
        frontmatter_lines.append(f'granola_folder: "{granola_folder}"')
    if meeting_note_id:
        frontmatter_lines.append(f'meeting_note_id: "{meeting_note_id}"')
    frontmatter_lines.append("---")

    body = "\n".join(frontmatter_lines) + "\n\n"
    body += "## ⬇️ AI Summary\n\n" + (summary or "(No summary)") + "\n\n"
    body += "## ⬇️ Action Items\n\n- [ ] (Add if needed)\n\n"
    body += "## ⬇️ Full Transcript\n\n" + (transcript or "(No transcript)") + "\n\n"
    body += "## ⬇️ Links\n\n"
    if granola_url:
        body += f"- [Granola note]({granola_url})\n"
    body += "\n"

    out_path.write_text(body, encoding="utf-8")
    return out_path


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        print("\nUsage: python scripts/import_granola_meetings.py <path-to-export-or-cache.json>")
        sys.exit(1)

    path = Path(sys.argv[1])
    if not path.exists():
        print(f"File not found: {path}")
        sys.exit(1)

    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"Failed to read JSON: {e}")
        sys.exit(1)

    meetings = extract_meetings(raw)
    if not meetings:
        print("No meeting-like array found in JSON. Expected:")
        print("  - A JSON array of objects with date, customer, transcript (or content/body), and optionally type, participants, summary, granola_url, granola_folder")
        print("  - Or a cache object with a 'documents' / 'notes' / 'items' array.")
        sys.exit(1)

    written = 0
    for row in meetings:
        m = row_to_meeting(row)
        if not m:
            continue
        p = write_meeting(m)
        if p:
            written += 1
            print(p.relative_to(ROOT))

    print(f"\nWrote {written} meeting file(s) under datasets/meetings/.")


if __name__ == "__main__":
    main()
