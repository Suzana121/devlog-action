"""Render ideas as Markdown files and as an HTML email."""

from __future__ import annotations

import html
import re
from datetime import date
from pathlib import Path

from devlog.models import Idea

LABELS = {
    "he": {
        "title": "רעיונות לפוסטים",
        "idea": "רעיון",
        "pillar": "עמוד תוכן",
        "why": "למה עכשיו",
        "evidence": "על מה זה מבוסס",
        "version": "גרסה",
        "visual": "הצעה לוויזואל",
        "warnings": "לבדוק לפני פרסום",
        "footer": "טיוטות בלבד. עורכים ומפרסמים ידנית.",
    },
    "en": {
        "title": "Post ideas",
        "idea": "Idea",
        "pillar": "Pillar",
        "why": "Why now",
        "evidence": "Based on",
        "version": "Version",
        "visual": "Visual idea",
        "warnings": "Check before posting",
        "footer": "Drafts only. Edit and publish by hand.",
    },
}


def slugify(text: str, max_len: int = 40) -> str:
    slug = re.sub(r"[^\w֐-׿]+", "-", text.lower()).strip("-")
    return slug[:max_len].strip("-") or "post"


def idea_markdown(idea: Idea, index: int, language: str) -> str:
    L = LABELS[language]
    c = idea.candidate
    lines = [
        f"## {L['idea']} {index}: {c.topic}",
        "",
        f"- **{L['pillar']}:** {c.pillar}",
        f"- **{L['why']}:** {idea.why_now}",
    ]
    if c.evidence:
        lines.append(f"- **{L['evidence']}:** " + "; ".join(c.evidence))
    lines.append(f"- **{L['visual']}:** {idea.visual}")
    for v, d in enumerate(idea.drafts, 1):
        lines += ["", f"### {L['version']} {v}", "", d.as_text()]
        if d.warnings:
            lines += ["", f"> **{L['warnings']}:**"] + [f"> - {w}" for w in d.warnings]
    return "\n".join(lines)


def ideas_markdown(ideas: list[Idea], day: date, language: str) -> str:
    L = LABELS[language]
    parts = [f"# {L['title']} {day.isoformat()}", ""]
    for i, idea in enumerate(ideas, 1):
        parts += [idea_markdown(idea, i, language), ""]
    parts.append(f"_{L['footer']}_")
    return "\n".join(parts) + "\n"


def write_files(ideas: list[Idea], day: date, language: str, out_dir: Path) -> list[Path]:
    (out_dir / "ideas").mkdir(parents=True, exist_ok=True)
    (out_dir / "drafts").mkdir(parents=True, exist_ok=True)
    written = []
    summary = out_dir / "ideas" / f"{day.isoformat()}.md"
    summary.write_text(ideas_markdown(ideas, day, language), encoding="utf-8")
    written.append(summary)
    for i, idea in enumerate(ideas, 1):
        name = f"{day.isoformat()}-{slugify(idea.candidate.topic)}.md"
        path = out_dir / "drafts" / name
        path.write_text(idea_markdown(idea, i, language) + "\n", encoding="utf-8")
        written.append(path)
    return written


def email_html(ideas: list[Idea], day: date, language: str) -> str:
    L = LABELS[language]
    direction = "rtl" if language == "he" else "ltr"
    e = html.escape
    out = [
        f'<html><body dir="{direction}" style="font-family:Arial,sans-serif;'
        f'max-width:640px;line-height:1.5">',
        f"<h1>{e(L['title'])} {day.isoformat()}</h1>",
    ]
    for i, idea in enumerate(ideas, 1):
        c = idea.candidate
        out.append(f"<h2>{e(L['idea'])} {i}: {e(c.topic)}</h2>")
        out.append(
            f"<p><b>{e(L['pillar'])}:</b> {e(c.pillar)}<br>"
            f"<b>{e(L['why'])}:</b> {e(idea.why_now)}<br>"
            f"<b>{e(L['visual'])}:</b> {e(idea.visual)}</p>"
        )
        for v, d in enumerate(idea.drafts, 1):
            body = e(d.as_text()).replace("\n", "<br>")
            out.append(
                f"<h3>{e(L['version'])} {v}</h3>"
                f'<div style="background:#f5f5f5;padding:12px;border-radius:8px">{body}</div>'
            )
            if d.warnings:
                items = "".join(f"<li>{e(w)}</li>" for w in d.warnings)
                out.append(f"<p><b>{e(L['warnings'])}:</b></p><ul>{items}</ul>")
    out.append(f"<p><i>{e(L['footer'])}</i></p></body></html>")
    return "".join(out)
