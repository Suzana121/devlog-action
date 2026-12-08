import httpx

from devlog.collect import GitHubCollector

from .conftest import SINCE, UNTIL


def _handler(request: httpx.Request) -> httpx.Response:
    path = request.url.path
    if path == "/users/octo/repos":
        return httpx.Response(
            200,
            json=[
                {"full_name": "octo/game", "fork": False, "pushed_at": "2026-12-10T10:00:00Z"},
                {"full_name": "octo/forked", "fork": True, "pushed_at": "2026-12-10T10:00:00Z"},
                {"full_name": "octo/old", "fork": False, "pushed_at": "2025-01-01T00:00:00Z"},
            ],
        )
    if path == "/repos/octo/game/commits":
        assert request.url.params["author"] == "octo"
        return httpx.Response(
            200,
            json=[
                {
                    "sha": "abc",
                    "html_url": "https://github.com/octo/game/commit/abc",
                    "commit": {
                        "message": "feat: chase state\n\nlong body",
                        "committer": {"date": "2026-12-10T10:00:00Z"},
                    },
                }
            ],
        )
    if path == "/repos/octo/game/pulls":
        return httpx.Response(
            200,
            json=[
                {
                    "number": 1,
                    "title": "AI",
                    "merged_at": "2026-12-11T00:00:00Z",
                    "user": {"login": "octo"},
                    "html_url": "",
                },
                {"number": 2, "title": "not merged", "merged_at": None, "user": {"login": "octo"}},
                {
                    "number": 3,
                    "title": "someone else",
                    "merged_at": "2026-12-11T00:00:00Z",
                    "user": {"login": "other"},
                },
                {
                    "number": 4,
                    "title": "too old",
                    "merged_at": "2026-01-01T00:00:00Z",
                    "user": {"login": "octo"},
                },
            ],
        )
    return httpx.Response(404)


def _collector() -> GitHubCollector:
    client = httpx.Client(
        base_url="https://api.github.com", transport=httpx.MockTransport(_handler)
    )
    return GitHubCollector(client, "octo")


def test_active_repos_skips_forks_and_stale() -> None:
    assert _collector().active_repos(SINCE) == ["octo/game"]


def test_collect_commits_and_merged_prs() -> None:
    activity = _collector().collect(SINCE, UNTIL)
    assert [c.title for c in activity.commits] == ["feat: chase state"]
    assert [p.number for p in activity.pull_requests] == [1]


def test_app_token_falls_back_to_public_repo_list() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/user/repos":
            return httpx.Response(403, json={"message": "Resource not accessible by integration"})
        return _handler(request)

    client = httpx.Client(
        base_url="https://api.github.com",
        headers={"Authorization": "Bearer app-token"},
        transport=httpx.MockTransport(handler),
    )
    assert GitHubCollector(client, "octo").active_repos(SINCE) == ["octo/game"]


def test_empty_repo_returns_nothing() -> None:
    client = httpx.Client(
        base_url="https://api.github.com",
        transport=httpx.MockTransport(lambda r: httpx.Response(409)),
    )
    assert GitHubCollector(client, "octo").commits("octo/empty", SINCE, UNTIL) == []
