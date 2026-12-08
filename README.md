# DevLog

**Turn your weekly GitHub activity into LinkedIn post drafts, delivered to your inbox.**

Most developers do interesting work every week and never write about it. DevLog reads
your commits and merged pull requests, picks the three things most worth sharing, and
emails you two draft versions of each post. You edit and publish by hand. DevLog never
touches LinkedIn.

[![CI](https://github.com/Suzana121/devlog-action/actions/workflows/ci.yml/badge.svg)](https://github.com/Suzana121/devlog-action/actions/workflows/ci.yml)

## How it works

```
GitHub REST API ──► collect ──► filter ──► rank ──► provider ──► guardrails ──► email + ideas/*.md
 commits, PRs        │           │          │         │              │
                     │      drop merges,    │    template (no key)   redact emails/phones,
                     │      bumps, typos    │    or any OpenAI-      flag invented numbers,
                     │                      │    compatible LLM      check length & hashtags
             weekly-notes.md        pillars, 4-week no-repeat rule,
             (your own notes)       blocked topics, one idea per pillar
```

- **Collect**: commits and merged PRs from every repo you pushed to this week (or a fixed list).
- **Filter**: removes noise like merge commits, dependency bumps, typo fixes and `chore:` commits.
- **Rank**: maps work to your *content pillars*, scores it (a merged PR counts 3× a commit,
  your own notes rank high), skips pillars you posted about recently and topics you blocked.
- **Write**: two drafts per idea in Hebrew or English. The default `template` provider needs no
  API key. Point it at any OpenAI-compatible endpoint (Groq, Gemini, Ollama, OpenAI…) for
  LLM-written drafts. If the LLM call fails, it falls back to templates.
- **Guardrails**: drafts never contain made-up facts by design. Missing details become
  `[TODO: ...]` placeholders, and any number that isn't in your activity is flagged for review.

## Quick start

1. Add `devlog.yml` to a repo (start from [`examples/devlog.yml`](examples/devlog.yml)).
2. Add secrets `SMTP_USER` and `SMTP_PASSWORD` (for Gmail, use an
   [App Password](https://support.google.com/accounts/answer/185833)).
3. Add `.github/workflows/devlog.yml`:

```yaml
name: Weekly DevLog
on:
  schedule:
    - cron: "17 5 * * 0"   # Sundays 05:17 UTC
  workflow_dispatch:

permissions:
  contents: write          # to commit ideas/ and drafts/

jobs:
  devlog:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: Suzana121/devlog-action@v1
        with:
          github-token: ${{ secrets.DEVLOG_READ_TOKEN || github.token }}
        env:
          SMTP_USER: ${{ secrets.SMTP_USER }}
          SMTP_PASSWORD: ${{ secrets.SMTP_PASSWORD }}
          LLM_API_KEY: ${{ secrets.LLM_API_KEY }}   # optional
```

The default `github.token` only sees public repos. To include private ones, create a
fine-grained token with read-only *Contents* and *Pull requests* access and save it as
`DEVLOG_READ_TOKEN`.

## Try it locally

```bash
pip install -e ".[dev]"
devlog run --config examples/devlog.yml --activity-file examples/sample-activity.json --dry-run
```

Or with your real activity: `GH_TOKEN=... devlog run --config devlog.yml --dry-run`.

## Development

```bash
pytest            # unit + end-to-end tests, GitHub and LLM calls are mocked with httpx.MockTransport
ruff check . && ruff format --check .
mypy src          # strict mode
```

## Roadmap

- [ ] Learn from post performance: log reactions, weight pillars and hook styles that work
- [ ] More hook styles and a Hebrew-tuned LLM prompt
- [ ] Publish to the GitHub Marketplace (`v1`)

## License

MIT
