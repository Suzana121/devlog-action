from datetime import date

from devlog.context import parse_notes, parse_post_log, recent_notes

NOTES = """# weekly-notes
Format: `- YYYY-MM-DD — what happened`

- 2026-12-08 — fixed the enemy pathfinding bug in Godot
- 2026-12-01 — solved 5 LeetCode SQL problems
* 2026-12-12: started the React books app search
- not a note
- 2026-13-40 — bad date
"""

MEMORY = """## Post log
| date | topic | language | link | notes |
|---|---|---|---|---|
| 2026-11-30 | LeetCode streak | he | https://x | 40 reactions |
| 2026-12-07 | Godot enemy AI | he | | |
"""


def test_parse_notes_accepts_common_separators() -> None:
    notes = parse_notes(NOTES)
    assert [n.day for n in notes] == [date(2026, 12, 8), date(2026, 12, 1), date(2026, 12, 12)]
    assert notes[0].text == "fixed the enemy pathfinding bug in Godot"


def test_recent_notes_window() -> None:
    notes = parse_notes(NOTES)
    recent = recent_notes(notes, today=date(2026, 12, 13), days=7)
    assert {n.day for n in recent} == {date(2026, 12, 8), date(2026, 12, 12)}


def test_parse_post_log_skips_header_rows() -> None:
    log = parse_post_log(MEMORY)
    assert [(e.day, e.topic) for e in log] == [
        (date(2026, 11, 30), "LeetCode streak"),
        (date(2026, 12, 7), "Godot enemy AI"),
    ]
