"""Deterministic drafts from YAML templates. Works with no API key at all."""

from __future__ import annotations

from functools import cache
from importlib import resources
from typing import Any

import yaml

from devlog.models import Candidate, Draft, Pillar

DEFAULT_HASHTAGS = {
    "he": ["#פיתוח", "#BuildInPublic", "#JuniorDeveloper"],
    "en": ["#BuildInPublic", "#SoftwareDevelopment", "#JuniorDeveloper"],
}


@cache
def load_templates(language: str) -> dict[str, Any]:
    text = resources.files("devlog.templates").joinpath(f"{language}.yml").read_text("utf-8")
    data: dict[str, Any] = yaml.safe_load(text)
    return data


def hashtags_for(pillar: Pillar | None, language: str) -> list[str]:
    tags = list(pillar.hashtags) if pillar else []
    for t in DEFAULT_HASHTAGS[language]:
        if len(tags) >= 5:
            break
        if t not in tags:
            tags.append(t)
    return tags[:5]


class TemplateProvider:
    name = "template"

    def write_drafts(
        self, candidate: Candidate, pillar: Pillar | None, language: str, count: int = 2
    ) -> list[Draft]:
        t = load_templates(language)
        missing = t["missing"]
        evidence = candidate.evidence or [missing.format(what=t["missing_work"])]
        values = {
            "pillar": candidate.pillar,
            "topic": candidate.topic,
            "main": evidence[0],
            "bullets": "\n".join(f"• {e}" for e in evidence[:4]),
            "challenge": missing.format(what=t["missing_challenge"]),
            "lesson": missing.format(what=t["missing_lesson"]),
            "next": missing.format(what=t["missing_next"]),
        }
        styles = t["styles"]
        drafts = []
        for i in range(count):
            style = styles[i % len(styles)]
            drafts.append(
                Draft(
                    hook=style["hook"].format(**values).strip(),
                    body=style["body"].format(**values).strip(),
                    cta=style.get("cta", "").format(**values).strip(),
                    hashtags=hashtags_for(pillar, language),
                )
            )
        return drafts
