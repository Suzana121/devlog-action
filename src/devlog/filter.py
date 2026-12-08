"""Drop noise from raw activity and group what is left by repository."""

from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass, field

from devlog.models import Activity, Commit

NOISE_PATTERNS = [
    r"^merge (branch|pull request|remote-tracking)",
    r"^(chore|build|ci|style)(\(.*\))?!?:",
    r"\b(bump|upgrade) .* (from|to) v?\d",
    r"^(wip|tmp|temp|test commit|initial commit|first commit|update readme)\b",
    r"^(fix )?typos?\b",
    r"^(format|formatting|lint|prettier|black)\b",
    r"^update [\w./-]+$",
    r"^\.?$",
]
_NOISE = [re.compile(p, re.IGNORECASE) for p in NOISE_PATTERNS]
_CONVENTIONAL = re.compile(r"^(\w+)(\([^)]*\))?!?:\s*(.+)$")


def is_noise(title: str) -> bool:
    t = title.strip()
    return len(t) < 4 or any(p.search(t) for p in _NOISE)


def clean_title(title: str) -> str:
    """Strip conventional-commit prefixes: 'feat(ui): add X' -> 'add X'."""
    m = _CONVENTIONAL.match(title.strip())
    return m.group(3).strip() if m else title.strip()


@dataclass
class RepoSummary:
    repo: str
    items: list[str] = field(default_factory=list)
    commit_count: int = 0
    pr_count: int = 0

    @property
    def weight(self) -> float:
        # A merged PR usually represents a finished unit of work.
        return self.commit_count + 3 * self.pr_count


def summarize(activity: Activity) -> list[RepoSummary]:
    by_repo: dict[str, RepoSummary] = defaultdict(lambda: RepoSummary(repo=""))
    pr_titles: set[str] = set()
    for pr in activity.pull_requests:
        s = by_repo[pr.repo]
        s.repo = pr.repo
        s.pr_count += 1
        title = clean_title(pr.title)
        pr_titles.add(title.lower())
        s.items.append(title)
    for c in _dedupe(activity.commits):
        if is_noise(c.title):
            continue
        s = by_repo[c.repo]
        s.repo = c.repo
        s.commit_count += 1
        title = clean_title(c.title)
        if title.lower() not in pr_titles and title not in s.items:
            s.items.append(title)
    return sorted(by_repo.values(), key=lambda s: s.weight, reverse=True)


def _dedupe(commits: list[Commit]) -> list[Commit]:
    seen: set[str] = set()
    out = []
    for c in commits:
        if c.sha not in seen:
            seen.add(c.sha)
            out.append(c)
    return out
