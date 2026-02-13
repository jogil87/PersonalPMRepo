#!/usr/bin/env python3
"""
Import from Granola's local cache (macOS): ~/Library/Application Support/Granola/cache-v3.json

Reads the cache, extracts documents with title/created_at/notes, converts to meeting .md files
in datasets/meetings/ with granola_url and optional participants from people.attendees.

Usage:
  python scripts/import_granola_cache.py
  python scripts/import_granola_cache.py /path/to/cache-v3.json
"""

import json
import re
import sys
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
MEETINGS_ROOT = ROOT / "datasets" / "meetings"
DEFAULT_CACHE = Path.home() / "Library/Application Support/Granola/cache-v3.json"


def extract_text_from_prosemirror(node):
    if not node:
        return ""
    if isinstance(node, str):
        return node
    if isinstance(node, dict):
        if node.get("type") == "text" and "text" in node:
            return node["text"]
        out = []
        for c in node.get("content") or []:
            out.append(extract_text_from_prosemirror(c))
        return "\n".join(out) if node.get("type") == "doc" else "".join(out)
    if isinstance(node, list):
        return " ".join(extract_text_from_prosemirror(c) for c in node)
    return ""


def slug(s: str, max_len: int = 50) -> str:
    s = (s or "meeting").strip()
    s = re.sub(r"[^\w\s-]", "", s)
    s = re.sub(r"[-\s]+", "-", s).strip("-")
    return (s[:max_len] or "meeting").lower()


def norm_date(created_at: str) -> str:
    if not created_at:
        return "2026-01-01"
    try:
        # ISO: 2026-01-28T18:16:30.552Z
        return created_at[:10]
    except Exception:
        return "2026-01-01"


def load_cache(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data.get("cache"), str):
        data = json.loads(data["cache"])
    return data.get("state", data)


def main():
    cache_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_CACHE
    if not cache_path.exists():
        print(f"Cache not found: {cache_path}")
        print("Default: ~/Library/Application Support/Granola/cache-v3.json")
        sys.exit(1)

    state = load_cache(cache_path)
    documents = state.get("documents") or {}
    shared = state.get("sharedDocuments") or {}
    all_docs = {**documents, **shared}

    if not all_docs:
        print("No documents in cache.")
        sys.exit(0)

    # Output under Internal/Granola/YYYY/ so user can move to Customers/ or Internal/Product later
    base_dir = MEETINGS_ROOT / "Internal" / "Granola"
    base_dir.mkdir(parents=True, exist_ok=True)

    written = 0
    for doc_id, d in all_docs.items():
        if d.get("deleted_at") or d.get("was_trashed"):
            continue
        title = (d.get("title") or "Untitled").strip()
        created_at = d.get("created_at") or ""
        date_str = norm_date(created_at)
        yyyy = date_str[:4] if len(date_str) >= 4 else "2026"

        # Transcript: prefer notes_plain, then notes_markdown, then ProseMirror notes
        transcript = (d.get("notes_plain") or "").strip()
        if not transcript:
            transcript = (d.get("notes_markdown") or "").strip()
        if not transcript:
            transcript = extract_text_from_prosemirror(d.get("notes") or "").strip()
        summary = (d.get("summary") or "").strip()

        # Participants from people.attendees and creator
        people = d.get("people") or {}
        attendees = people.get("attendees") or []
        creator = people.get("creator") or {}
        participants = [creator.get("name")] if creator.get("name") else []
        for a in attendees:
            name = a.get("name") if isinstance(a, dict) else str(a)
            if name and name not in participants:
                participants.append(name)
        participants = [p for p in participants if p]

        granola_url = f"https://app.granola.so/notes/{doc_id}" if doc_id else ""

        # One file per doc
        year_dir = base_dir / yyyy
        year_dir.mkdir(parents=True, exist_ok=True)
        title_slug = slug(title)
        filename = f"{date_str}_{title_slug}.md"
        out_path = year_dir / filename

        # Avoid overwrite with same date+title
        if out_path.exists():
            idx = 1
            while out_path.exists():
                filename = f"{date_str}_{title_slug}-{idx}.md"
                out_path = year_dir / filename
                idx += 1

        parts_yaml = "[" + ", ".join(f'"{p}"' for p in participants) + "]" if participants else "[]"
        front = [
            "---",
            f'date: "{date_str}"',
            'type: "general"',
            'customer: "Internal"',
            'companies: ["Internal"]',
            f"participants: {parts_yaml}",
            f'granola_url: "{granola_url}"',
            'granola_folder: "Granola"',
            f'meeting_note_id: "{doc_id}"',
            "---",
        ]
        body = "\n".join(front) + "\n\n"
        body += "## ⬇️ AI Summary\n\n" + (summary or "(No summary)") + "\n\n"
        body += "## ⬇️ Action Items\n\n- [ ] (Add if needed)\n\n"
        body += "## ⬇️ Full Transcript\n\n" + (transcript or "(No transcript)") + "\n\n"
        body += "## ⬇️ Links\n\n"
        if granola_url:
            body += f"- [Granola note]({granola_url})\n"
        body += "\n"

        out_path.write_text(body, encoding="utf-8")
        written += 1
        print(out_path.relative_to(ROOT))

    print(f"\nImported {written} note(s) to datasets/meetings/Internal/Granola/")

if __name__ == "__main__":
    main()
