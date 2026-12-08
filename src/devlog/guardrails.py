"""Checks every draft must pass before it reaches the user.

Drafts are never published automatically, so problems are reported as warnings
(and private data is redacted) rather than silently dropped.
"""

from __future__ import annotations

import re

from devlog.models import Draft

MIN_WORDS, MAX_WORDS = 80, 200
MIN_TAGS, MAX_TAGS = 3, 5

EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE = re.compile(r"(?<!\w)(?:\+?\d[\d\s().-]{7,}\d)(?!\w)")
NUMBER = re.compile(r"(?<![\w#])\d+(?:[.,]\d+)?%?")
PLACEHOLDER = re.compile(r"\[(?:להשלים|TODO):[^\]]*\]")


def word_count(text: str) -> int:
    return len(PLACEHOLDER.sub(" X ", text).split())


def redact(text: str) -> tuple[str, bool]:
    new = EMAIL.sub("[removed]", text)
    new = PHONE.sub("[removed]", new)
    return new, new != text


def invented_numbers(text: str, source: str) -> list[str]:
    """Numbers in the draft that do not appear anywhere in the source facts."""
    allowed = set(NUMBER.findall(source))
    found = NUMBER.findall(PLACEHOLDER.sub("", text))
    return sorted({n for n in found if n not in allowed})


def check(draft: Draft, source: str) -> Draft:
    for attr in ("hook", "body", "cta"):
        value, changed = redact(getattr(draft, attr))
        if changed:
            setattr(draft, attr, value)
            draft.warnings.append(f"removed an email/phone number from the {attr}")

    words = word_count(draft.body)
    has_placeholders = bool(PLACEHOLDER.search(draft.body))
    too_short = words < MIN_WORDS and not has_placeholders  # filling them adds words
    if too_short or words > MAX_WORDS:
        draft.warnings.append(f"body has {words} words (target {MIN_WORDS}-{MAX_WORDS})")

    if not MIN_TAGS <= len(draft.hashtags) <= MAX_TAGS:
        draft.warnings.append(f"{len(draft.hashtags)} hashtags (target {MIN_TAGS}-{MAX_TAGS})")

    numbers = invented_numbers(f"{draft.hook}\n{draft.body}", source)
    if numbers:
        draft.warnings.append(
            "numbers not found in your activity, check them: " + ", ".join(numbers)
        )

    if PLACEHOLDER.search(draft.as_text()):
        draft.warnings.append("has [placeholders] to fill in before posting")
    return draft
