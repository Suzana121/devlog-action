from datetime import date

from devlog.config import Config
from devlog.filter import summarize
from devlog.models import Activity, Candidate, Note, PostLogEntry
from devlog.rank import build_candidates, is_blocked, match_pillar, select

from .conftest import TODAY


def test_match_pillar_prefers_repo_mapping(cfg: Config) -> None:
    assert match_pillar(cfg.pillars, "octo/books-app", "godot godot") == "Books app"
    assert match_pillar(cfg.pillars, None, "Solved LeetCode and SQL") == "Learning"
    assert match_pillar(cfg.pillars, None, "went hiking") is None


def test_unmapped_repos_are_ignored(cfg: Config, activity: Activity) -> None:
    cands = build_candidates(cfg, summarize(activity), [], TODAY)
    assert all("dotfiles" not in c.topic for c in cands)


def test_select_one_per_pillar_and_notes(cfg: Config, activity: Activity) -> None:
    notes = [Note(day=date(2026, 12, 12), text="LeetCode: sliding window finally clicked")]
    cands = build_candidates(cfg, summarize(activity), notes, TODAY)
    chosen = select(cfg, cands, [], TODAY)
    assert len(chosen) == 3
    assert len({c.pillar for c in chosen}) == 3
    assert chosen[0].pillar in {"Godot RPG", "Learning"}


def test_recent_post_on_same_pillar_is_skipped(cfg: Config, activity: Activity) -> None:
    log = [PostLogEntry(day=date(2026, 12, 1), topic="Godot RPG devlog #3")]
    chosen = select(cfg, build_candidates(cfg, summarize(activity), [], TODAY), log, TODAY)
    assert "Godot RPG" not in {c.pillar for c in chosen}


def test_old_post_does_not_block(cfg: Config, activity: Activity) -> None:
    log = [PostLogEntry(day=date(2026, 10, 1), topic="Godot RPG devlog #1")]
    chosen = select(cfg, build_candidates(cfg, summarize(activity), [], TODAY), log, TODAY)
    assert chosen[0].pillar == "Godot RPG"


def test_blocked_topic_until_date(cfg: Config) -> None:
    cand = Candidate(pillar="Learning", topic="thinking about a COBOL course", evidence=[])
    assert is_blocked(cfg, cand, TODAY)
    assert not is_blocked(cfg, cand, date(2027, 1, 2))


def test_evergreen_fills_empty_week(cfg: Config) -> None:
    chosen = select(cfg, [], [], TODAY)
    assert [c.source for c in chosen] == ["evergreen"] * 3
