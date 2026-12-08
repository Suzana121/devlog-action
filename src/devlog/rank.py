"""Turn activity and notes into scored post candidates and pick the best ones."""

from __future__ import annotations

import re
from datetime import date, timedelta

from devlog.config import Config
from devlog.filter import RepoSummary
from devlog.models import Candidate, Note, Pillar, PostLogEntry

NOTE_BASE_SCORE = 6.0  # a note is a deliberate signal from the user
EVERGREEN_SCORE = 0.5
_WORD = re.compile(r"[\w֐-׿]{4,}", re.UNICODE)


def _words(text: str) -> set[str]:
    return {w.lower() for w in _WORD.findall(text)}


def match_pillar(pillars: list[Pillar], repo: str | None, text: str) -> str | None:
    if repo:
        short = repo.split("/")[-1].lower()
        for p in pillars:
            if any(r.lower() in (repo.lower(), short) for r in p.repos):
                return p.name
    lowered = text.lower()
    best: tuple[int, str] | None = None
    for p in pillars:
        hits = sum(1 for k in p.keywords if k in lowered)
        if hits and (best is None or hits > best[0]):
            best = (hits, p.name)
    return best[1] if best else None


def build_candidates(
    cfg: Config, summaries: list[RepoSummary], notes: list[Note], today: date
) -> list[Candidate]:
    candidates: list[Candidate] = []
    for s in summaries:
        if not s.items:
            continue
        text = " ".join(s.items)
        pillar = match_pillar(cfg.pillars, s.repo, text)
        if pillar is None:
            continue
        candidates.append(
            Candidate(
                pillar=pillar,
                topic=f"{s.repo.split('/')[-1]}: {s.items[0]}",
                evidence=s.items[:6],
                score=s.weight,
                source="github",
            )
        )
    for n in notes:
        pillar = match_pillar(cfg.pillars, None, n.text)
        if pillar is None:
            continue
        age = (today - n.day).days
        candidates.append(
            Candidate(
                pillar=pillar,
                topic=n.text,
                evidence=[n.text],
                score=NOTE_BASE_SCORE + max(0, cfg.days - age) * 0.3,
                source="note",
            )
        )
    return candidates


def is_blocked(cfg: Config, cand: Candidate, today: date) -> bool:
    text = " ".join([cand.topic, *cand.evidence]).lower()
    return any(b.keyword in text and today < b.until for b in cfg.blocked)


def recently_posted(cfg: Config, cand: Candidate, log: list[PostLogEntry], today: date) -> bool:
    window_start = today - timedelta(days=cfg.repeat_window_days)
    cand_words = _words(" ".join([cand.topic, *cand.evidence]))
    for entry in log:
        if entry.day < window_start:
            continue
        topic = entry.topic.lower()
        if cand.pillar.lower() in topic or topic in cand.topic.lower():
            return True
        if len(cand_words & _words(entry.topic)) >= 2:
            return True
    return False


def select(
    cfg: Config, candidates: list[Candidate], log: list[PostLogEntry], today: date
) -> list[Candidate]:
    allowed = [
        c
        for c in candidates
        if not is_blocked(cfg, c, today) and not recently_posted(cfg, c, log, today)
    ]
    allowed.sort(key=lambda c: c.score, reverse=True)

    chosen: list[Candidate] = []
    used: set[str] = set()
    for c in allowed:  # first pass: one idea per pillar
        if c.pillar not in used:
            chosen.append(c)
            used.add(c.pillar)
        if len(chosen) == cfg.ideas_count:
            return chosen
    for c in allowed:  # second pass: fill remaining slots
        if c not in chosen:
            chosen.append(c)
        if len(chosen) == cfg.ideas_count:
            return chosen
    for p in cfg.pillars:  # nothing left: evergreen ideas from unused pillars
        if len(chosen) == cfg.ideas_count:
            break
        cand = Candidate(
            pillar=p.name, topic=p.name, evidence=[], score=EVERGREEN_SCORE, source="evergreen"
        )
        if p.name not in used and not recently_posted(cfg, cand, log, today):
            chosen.append(cand)
            used.add(p.name)
    return chosen
