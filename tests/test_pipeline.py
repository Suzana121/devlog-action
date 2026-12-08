from pathlib import Path

from devlog import render
from devlog.cli import plan_ideas
from devlog.config import Config
from devlog.models import Activity

from .conftest import TODAY


def test_end_to_end_files_and_email(cfg: Config, activity: Activity, tmp_path: Path) -> None:
    (tmp_path / "notes.md").write_text(
        "- 2026-12-12 — LeetCode sliding window finally clicked\n"
        "- 2026-12-11 — thinking about the COBOL course\n",
        encoding="utf-8",
    )
    (tmp_path / "memory.md").write_text("| date | topic |\n|---|---|\n", encoding="utf-8")

    ideas = plan_ideas(cfg, activity, tmp_path, TODAY)
    assert len(ideas) == 3
    assert all(len(i.drafts) == 2 for i in ideas)
    assert not any("cobol" in i.candidate.topic.lower() for i in ideas)

    paths = render.write_files(ideas, TODAY, "he", tmp_path)
    assert paths[0] == tmp_path / "ideas" / "2026-12-13.md"
    assert len(paths) == 4
    summary = paths[0].read_text(encoding="utf-8")
    assert "רעיון 1" in summary and "גרסה 2" in summary

    html = render.email_html(ideas, TODAY, "he")
    assert 'dir="rtl"' in html and "<script" not in html


def test_slugify_keeps_hebrew() -> None:
    assert render.slugify("Godot: תיקון באג!") == "godot-תיקון-באג"
