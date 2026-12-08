"""Read user-written context: weekly notes and the post log."""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path

from devlog.models import Note, PostLogEntry

_NOTE = re.compile(r"^\s*[-*]\s*(\d{4}-\d{2}-\d{2})\s*[—–:-]+\s*(.+?)\s*$")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def parse_notes(text: str) -> list[Note]:
    """Lines like `- 2026-12-08 — fixed pathfinding in Godot`."""
    notes = []
    for line in text.splitlines():
        m = _NOTE.match(line)
        if m:
            try:
                notes.append(Note(day=date.fromisoformat(m.group(1)), text=m.group(2)))
            except ValueError:
                continue
    return notes


def recent_notes(notes: list[Note], today: date, days: int) -> list[Note]:
    return [n for n in notes if 0 <= (today - n.day).days < days]


def parse_post_log(text: str) -> list[PostLogEntry]:
    """Markdown table rows whose first two cells are `date | topic`."""
    entries = []
    for line in text.splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 2 and _DATE.match(cells[0]):
            try:
                entries.append(PostLogEntry(day=date.fromisoformat(cells[0]), topic=cells[1]))
            except ValueError:
                continue
    return entries


def read_optional(path: str | None, base: Path) -> str:
    if not path:
        return ""
    p = base / path
    return p.read_text(encoding="utf-8") if p.exists() else ""
