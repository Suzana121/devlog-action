import pytest

from devlog.filter import clean_title, is_noise, summarize
from devlog.models import Activity


@pytest.mark.parametrize(
    "title",
    [
        "Merge branch 'main' into dev",
        "Merge pull request #3 from octo/x",
        "chore: bump deps",
        "ci(actions): cache pip",
        "Bump httpx from 0.26 to 0.27",
        "wip",
        "fix typo",
        "Update README.md",
        "x",
    ],
)
def test_noise_is_dropped(title: str) -> None:
    assert is_noise(title)


@pytest.mark.parametrize(
    "title",
    ["feat: add login", "Fix enemies stuck on stairs", "refactor scoring into a service"],
)
def test_real_work_is_kept(title: str) -> None:
    assert not is_noise(title)


def test_clean_title_strips_conventional_prefix() -> None:
    assert clean_title("feat(ai)!: chase state") == "chase state"
    assert clean_title("plain message") == "plain message"


def test_summarize_groups_and_weights(activity: Activity) -> None:
    summaries = summarize(activity)
    top = summaries[0]
    assert top.repo == "octo/RPG-3D-Game"
    assert top.pr_count == 1
    assert top.commit_count == 2  # merge + bump dropped
    assert top.items[0] == "Enemy AI: chase and patrol states"  # PR first
    assert "enemy pathfinding with NavigationAgent3D" in top.items
    assert [s.repo for s in summaries].count("octo/books-app") == 1
