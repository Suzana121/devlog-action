"""Collect a user's recent GitHub activity through the REST API."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import httpx

from devlog.models import Activity, Commit, PullRequest

API = "https://api.github.com"
PER_PAGE = 100
MAX_PAGES = 5


def _parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


class GitHubCollector:
    def __init__(self, client: httpx.Client, user: str) -> None:
        self.client = client
        self.user = user

    @classmethod
    def create(cls, user: str, token: str | None = None) -> GitHubCollector:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "devlog-action",
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"
        return cls(httpx.Client(base_url=API, headers=headers, timeout=30), user)

    def _paged(self, path: str, params: dict[str, Any]) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        for page in range(1, MAX_PAGES + 1):
            resp = self.client.get(path, params={**params, "per_page": PER_PAGE, "page": page})
            if resp.status_code == 409:  # empty repository
                return items
            resp.raise_for_status()
            batch = resp.json()
            items.extend(batch)
            if len(batch) < PER_PAGE:
                break
        return items

    def active_repos(self, since: datetime) -> list[str]:
        """Repos the user owns or can access that were pushed to since `since`."""
        params: dict[str, Any] = {"sort": "pushed", "direction": "desc"}
        public_path = f"/users/{self.user}/repos"
        raw: list[dict[str, Any]]
        if "Authorization" in self.client.headers:
            try:
                # Includes private repos, but only works with a personal token.
                raw = self._paged("/user/repos", {**params, "affiliation": "owner"})
            except httpx.HTTPStatusError as exc:
                # The Actions GITHUB_TOKEN is an app token and gets 403 here.
                if exc.response.status_code not in (401, 403):
                    raise
                raw = self._paged(public_path, params)
        else:
            raw = self._paged(public_path, params)
        repos = []
        for r in raw:
            pushed = r.get("pushed_at")
            if r.get("fork") or not pushed:
                continue
            if _parse_time(pushed) < since:
                break
            repos.append(str(r["full_name"]))
        return repos

    def commits(self, repo: str, since: datetime, until: datetime) -> list[Commit]:
        raw = self._paged(
            f"/repos/{repo}/commits",
            {"author": self.user, "since": since.isoformat(), "until": until.isoformat()},
        )
        out = []
        for c in raw:
            info = c["commit"]
            out.append(
                Commit(
                    repo=repo,
                    sha=c["sha"],
                    message=info.get("message", ""),
                    committed_at=_parse_time(info["committer"]["date"]),
                    url=c.get("html_url", ""),
                )
            )
        return out

    def merged_pulls(self, repo: str, since: datetime, until: datetime) -> list[PullRequest]:
        raw = self._paged(
            f"/repos/{repo}/pulls",
            {"state": "closed", "sort": "updated", "direction": "desc"},
        )
        out = []
        for pr in raw:
            merged = pr.get("merged_at")
            author = (pr.get("user") or {}).get("login", "")
            if not merged or author.lower() != self.user.lower():
                continue
            merged_at = _parse_time(merged)
            if since <= merged_at <= until:
                out.append(
                    PullRequest(
                        repo=repo,
                        number=int(pr["number"]),
                        title=str(pr["title"]),
                        merged_at=merged_at,
                        url=str(pr.get("html_url", "")),
                    )
                )
        return out

    def collect(self, since: datetime, until: datetime, repos: list[str] | None = None) -> Activity:
        activity = Activity(since=since, until=until)
        for repo in repos or self.active_repos(since):
            activity.commits.extend(self.commits(repo, since, until))
            activity.pull_requests.extend(self.merged_pulls(repo, since, until))
        return activity
