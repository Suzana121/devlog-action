"""Build the final ideas (with drafts) from selected candidates."""

from __future__ import annotations

from devlog import guardrails
from devlog.config import Config
from devlog.models import Candidate, Idea
from devlog.providers.base import Provider

WHY_NOW = {
    "he": {
        "github": "פעילות טרייה בגיטהאב השבוע",
        "note": "כתבת על זה בהערות השבוע",
        "evergreen": "לא היה פוסט בנושא הזה לאחרונה",
    },
    "en": {
        "github": "fresh GitHub activity this week",
        "note": "you wrote about it in this week's notes",
        "evergreen": "no recent post on this pillar",
    },
}

VISUAL = {
    "he": {
        "github": "צילום מסך של ה-PR או GIF קצר של הפיצ'ר עובד",
        "note": "צילום מסך או תמונה מהעבודה עצמה",
        "evergreen": "דיאגרמה פשוטה או צילום מסך מהפרויקט",
    },
    "en": {
        "github": "screenshot of the PR or a short GIF of the feature working",
        "note": "a screenshot or photo of the work itself",
        "evergreen": "a simple diagram or a project screenshot",
    },
}


def build_ideas(cfg: Config, chosen: list[Candidate], provider: Provider) -> list[Idea]:
    pillars = {p.name: p for p in cfg.pillars}
    ideas = []
    for cand in chosen:
        source_text = "\n".join([cand.topic, *cand.evidence])
        drafts = provider.write_drafts(cand, pillars.get(cand.pillar), cfg.language, count=2)
        drafts = [guardrails.check(d, source_text) for d in drafts]
        ideas.append(
            Idea(
                candidate=cand,
                why_now=WHY_NOW[cfg.language][cand.source],
                drafts=drafts,
                visual=VISUAL[cfg.language][cand.source],
            )
        )
    return ideas
