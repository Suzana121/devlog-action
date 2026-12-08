from devlog.guardrails import check, invented_numbers, redact, word_count
from devlog.models import Draft


def _draft(body: str, tags: int = 3) -> Draft:
    return Draft(hook="hook", body=body, hashtags=[f"#t{i}" for i in range(tags)])


def test_redacts_email_and_phone() -> None:
    text, changed = redact("write me at me@example.com or +972 50-123-4567")
    assert changed
    assert "example.com" not in text and "123" not in text


def test_word_count_treats_placeholder_as_one_word() -> None:
    assert word_count("one two [להשלים: a long missing detail here]") == 3


def test_invented_numbers_flags_only_new_numbers() -> None:
    assert invented_numbers("cut load time by 40% across 3 pages", "3 pages refactored") == ["40%"]
    assert invented_numbers("ignore #2 hashtags", "") == []


def test_check_reports_length_tags_and_numbers() -> None:
    d = check(_draft("short body with 99 bugs", tags=1), source="fixed bugs")
    joined = " | ".join(d.warnings)
    assert "words" in joined and "hashtags" in joined and "99" in joined


def test_check_clean_draft_has_no_warnings() -> None:
    body = " ".join(["word"] * 100)
    assert check(_draft(body), source="").warnings == []


def test_check_redacts_inside_draft() -> None:
    d = check(_draft(" ".join(["w"] * 90) + " mail a@b.co"), source="")
    assert "a@b.co" not in d.body
    assert any("email" in w for w in d.warnings)


def test_short_body_with_placeholders_is_not_flagged_for_length() -> None:
    d = check(_draft("short [TODO: add the story]"), source="")
    assert not any("words" in w for w in d.warnings)
    assert any("placeholders" in w for w in d.warnings)
