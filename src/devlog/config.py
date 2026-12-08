"""Load the user's devlog.yml configuration."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

import yaml

from devlog.models import BlockedTopic, Pillar


class ConfigError(ValueError):
    pass


@dataclass
class Config:
    github_user: str
    pillars: list[Pillar]
    language: str = "he"
    days: int = 7
    repos: list[str] = field(default_factory=list)
    ideas_count: int = 3
    repeat_window_days: int = 28
    blocked: list[BlockedTopic] = field(default_factory=list)
    notes_file: str | None = None
    post_log_file: str | None = None
    output_dir: str = "."
    provider: str = "template"
    model: str = ""
    base_url: str = ""


def _str_tuple(value: Any) -> tuple[str, ...]:
    if value is None:
        return ()
    if isinstance(value, str):
        return (value,)
    return tuple(str(v) for v in value)


def parse_config(raw: dict[str, Any]) -> Config:
    if not raw.get("github_user"):
        raise ConfigError("github_user is required")
    pillars_raw = raw.get("pillars") or []
    if not pillars_raw:
        raise ConfigError("at least one pillar is required")
    pillars = []
    for p in pillars_raw:
        if "name" not in p:
            raise ConfigError(f"pillar without a name: {p!r}")
        pillars.append(
            Pillar(
                name=str(p["name"]),
                repos=_str_tuple(p.get("repos")),
                keywords=tuple(k.lower() for k in _str_tuple(p.get("keywords"))),
                hashtags=_str_tuple(p.get("hashtags")),
            )
        )
    language = str(raw.get("language", "he"))
    if language not in {"he", "en"}:
        raise ConfigError("language must be 'he' or 'en'")
    blocked = []
    for b in raw.get("blocked_topics") or []:
        until = b["until"]
        if not isinstance(until, date):
            until = date.fromisoformat(str(until))
        blocked.append(BlockedTopic(keyword=str(b["keyword"]).lower(), until=until))
    llm = raw.get("llm") or {}
    return Config(
        github_user=str(raw["github_user"]),
        pillars=pillars,
        language=language,
        days=int(raw.get("days", 7)),
        repos=list(_str_tuple(raw.get("repos"))),
        ideas_count=int(raw.get("ideas_count", 3)),
        repeat_window_days=int(raw.get("repeat_window_days", 28)),
        blocked=blocked,
        notes_file=raw.get("notes_file"),
        post_log_file=raw.get("post_log_file"),
        output_dir=str(raw.get("output_dir", ".")),
        provider=str(llm.get("provider", "template")),
        model=str(llm.get("model", "")),
        base_url=str(llm.get("base_url", "")),
    )


def load_config(path: str | Path) -> Config:
    p = Path(path)
    if not p.exists():
        raise ConfigError(f"config file not found: {p}")
    raw = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    if not isinstance(raw, dict):
        raise ConfigError("config root must be a mapping")
    return parse_config(raw)
