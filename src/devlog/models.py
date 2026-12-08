"""Plain data types shared across the pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime


@dataclass(frozen=True)
class Commit:
    repo: str
    sha: str
    message: str
    committed_at: datetime
    url: str

    @property
    def title(self) -> str:
        return self.message.splitlines()[0].strip() if self.message else ""


@dataclass(frozen=True)
class PullRequest:
    repo: str
    number: int
    title: str
    merged_at: datetime
    url: str


@dataclass
class Activity:
    """Everything a user did in the collection window."""

    since: datetime
    until: datetime
    commits: list[Commit] = field(default_factory=list)
    pull_requests: list[PullRequest] = field(default_factory=list)


@dataclass(frozen=True)
class Note:
    day: date
    text: str


@dataclass(frozen=True)
class PostLogEntry:
    day: date
    topic: str


@dataclass(frozen=True)
class Pillar:
    name: str
    repos: tuple[str, ...] = ()
    keywords: tuple[str, ...] = ()
    hashtags: tuple[str, ...] = ()


@dataclass(frozen=True)
class BlockedTopic:
    keyword: str
    until: date


@dataclass
class Candidate:
    """A possible post topic, built from activity or a note."""

    pillar: str
    topic: str
    evidence: list[str]
    score: float = 0.0
    source: str = "github"  # "github" | "note"


@dataclass
class Draft:
    hook: str
    body: str
    hashtags: list[str]
    cta: str = ""
    warnings: list[str] = field(default_factory=list)

    def as_text(self) -> str:
        parts = [self.hook, "", self.body]
        if self.cta:
            parts += ["", self.cta]
        parts += ["", " ".join(self.hashtags)]
        return "\n".join(parts)


@dataclass
class Idea:
    candidate: Candidate
    why_now: str
    drafts: list[Draft] = field(default_factory=list)
    visual: str = ""
