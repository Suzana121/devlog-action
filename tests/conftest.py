from __future__ import annotations

from datetime import UTC, date, datetime

import pytest

from devlog.config import Config, parse_config
from devlog.models import Activity, Commit, PullRequest

TODAY = date(2026, 12, 13)
SINCE = datetime(2026, 12, 6, tzinfo=UTC)
UNTIL = datetime(2026, 12, 13, 23, 59, tzinfo=UTC)


@pytest.fixture
def cfg() -> Config:
    return parse_config(
        {
            "github_user": "octo",
            "language": "he",
            "pillars": [
                {
                    "name": "Godot RPG",
                    "repos": ["RPG-3D-Game"],
                    "keywords": ["godot", "enemy", "pathfinding"],
                    "hashtags": ["#Godot", "#GameDev"],
                },
                {"name": "Learning", "keywords": ["leetcode", "sql"]},
                {"name": "Books app", "repos": ["books-app"], "keywords": ["react"]},
            ],
            "blocked_topics": [{"keyword": "cobol", "until": "2027-01-01"}],
            "notes_file": "notes.md",
            "post_log_file": "memory.md",
        }
    )


def commit(repo: str, msg: str, sha: str = "") -> Commit:
    return Commit(
        repo=repo,
        sha=sha or str(abs(hash((repo, msg)))),
        message=msg,
        committed_at=datetime(2026, 12, 10, tzinfo=UTC),
        url="",
    )


@pytest.fixture
def activity() -> Activity:
    return Activity(
        since=SINCE,
        until=UNTIL,
        commits=[
            commit("octo/RPG-3D-Game", "feat(ai): enemy pathfinding with NavigationAgent3D"),
            commit("octo/RPG-3D-Game", "fix: enemies stuck on stairs"),
            commit("octo/RPG-3D-Game", "Merge branch 'main' of github.com:octo/RPG"),
            commit("octo/RPG-3D-Game", "chore: bump godot-jolt from 0.12 to 0.13"),
            commit("octo/books-app", "add search bar"),
            commit("octo/dotfiles", "tweak zsh prompt"),
        ],
        pull_requests=[
            PullRequest(
                repo="octo/RPG-3D-Game",
                number=7,
                title="Enemy AI: chase and patrol states",
                merged_at=datetime(2026, 12, 11, tzinfo=UTC),
                url="",
            )
        ],
    )
