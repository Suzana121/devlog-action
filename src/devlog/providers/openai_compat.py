"""Any OpenAI-compatible chat endpoint: Ollama, Groq, Gemini, OpenAI, OpenRouter..."""

from __future__ import annotations

import json
import re
from typing import Any

import httpx

from devlog.models import Candidate, Draft, Pillar
from devlog.providers.base import Provider
from devlog.providers.template import hashtags_for

SYSTEM = {
    "he": (
        "את/ה עוזר/ת כתיבה לפוסטים בלינקדאין של מפתח/ת ג'וניור. כתוב/י בעברית, בגוף ראשון, "
        "פסקאות קצרות עם שורה ריקה ביניהן, לכל היותר 1-2 אימוג'ים. "
        "אסור להמציא הישגים, מספרים, מקומות עבודה או ציטוטים. "
        "אם חסר פרט, כתוב/י [להשלים: ...]. אל תכלול/י טלפון, מייל או פרטים אישיים."
    ),
    "en": (
        "You help a junior developer write LinkedIn posts. First person, short paragraphs "
        "separated by blank lines, at most 1-2 emojis. Never invent achievements, numbers, "
        "jobs or quotes. If a detail is missing write [TODO: ...]. "
        "Never include phone numbers, emails or private details."
    ),
}

USER_TEMPLATE = """Pillar: {pillar}
Topic: {topic}
What actually happened (only use these facts):
{evidence}

Write {count} different versions of one LinkedIn post. Each version needs:
- "hook": one strong first line
- "body": 80-200 words
- "cta": an optional short question to readers (may be "")
- "hashtags": 3-5 hashtags
Reply with JSON only: {{"versions": [{{"hook": "...", "body": "...", "cta": "...",
"hashtags": ["#..."]}}]}}"""

_JSON_BLOCK = re.compile(r"\{.*\}", re.DOTALL)


class OpenAICompatProvider:
    name = "openai-compatible"

    def __init__(
        self,
        base_url: str,
        model: str,
        api_key: str,
        fallback: Provider,
        client: httpx.Client | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = api_key
        self.fallback = fallback
        self.client = client or httpx.Client(timeout=120)

    def _chat(self, system: str, user: str) -> str:
        headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}
        resp = self.client.post(
            f"{self.base_url}/chat/completions",
            headers=headers,
            json={
                "model": self.model,
                "temperature": 0.7,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            },
        )
        resp.raise_for_status()
        return str(resp.json()["choices"][0]["message"]["content"])

    def write_drafts(
        self, candidate: Candidate, pillar: Pillar | None, language: str, count: int = 2
    ) -> list[Draft]:
        evidence = "\n".join(f"- {e}" for e in candidate.evidence) or "- (none: ask the user)"
        prompt = USER_TEMPLATE.format(
            pillar=candidate.pillar, topic=candidate.topic, evidence=evidence, count=count
        )
        try:
            drafts = parse_versions(self._chat(SYSTEM[language], prompt))
        except (httpx.HTTPError, ValueError, KeyError) as exc:
            drafts = self.fallback.write_drafts(candidate, pillar, language, count)
            for d in drafts:
                d.warnings.append(f"LLM failed, used templates instead: {exc}")
            return drafts
        for d in drafts:
            if not d.hashtags:
                d.hashtags = hashtags_for(pillar, language)
        return drafts[:count]


def parse_versions(content: str) -> list[Draft]:
    match = _JSON_BLOCK.search(content)
    if not match:
        raise ValueError("no JSON object in model reply")
    data: Any = json.loads(match.group(0))
    versions = data.get("versions") if isinstance(data, dict) else None
    if not versions:
        raise ValueError("model reply has no versions")
    drafts = []
    for v in versions:
        tags = [str(t) if str(t).startswith("#") else f"#{t}" for t in v.get("hashtags", [])]
        drafts.append(
            Draft(
                hook=str(v["hook"]).strip(),
                body=str(v["body"]).strip(),
                cta=str(v.get("cta", "")).strip(),
                hashtags=tags,
            )
        )
    return drafts
