from __future__ import annotations

from typing import Protocol

from devlog.models import Candidate, Draft, Pillar


class Provider(Protocol):
    name: str

    def write_drafts(
        self, candidate: Candidate, pillar: Pillar | None, language: str, count: int = 2
    ) -> list[Draft]:
        """Return `count` alternative drafts for one post idea."""
        ...
