"""Command line entry point: `devlog run`."""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path

import httpx

from devlog import context, filter, rank, render
from devlog.collect import GitHubCollector
from devlog.compose import build_ideas
from devlog.config import Config, ConfigError, load_config
from devlog.models import Activity, Commit, Idea, PullRequest
from devlog.notify import EmailSettings, build_message, send_email, write_job_summary
from devlog.providers import get_provider


def load_activity(path: Path, since: datetime, until: datetime) -> Activity:
    """Offline activity from JSON: {"commits": [{repo, message}], "pull_requests": [...]}."""
    data = json.loads(path.read_text(encoding="utf-8"))
    activity = Activity(since=since, until=until)
    for i, c in enumerate(data.get("commits", [])):
        activity.commits.append(
            Commit(
                repo=c["repo"],
                sha=c.get("sha", str(i)),
                message=c["message"],
                committed_at=until,
                url=c.get("url", ""),
            )
        )
    for i, p in enumerate(data.get("pull_requests", [])):
        activity.pull_requests.append(
            PullRequest(
                repo=p["repo"],
                number=int(p.get("number", i)),
                title=p["title"],
                merged_at=until,
                url=p.get("url", ""),
            )
        )
    return activity


def plan_ideas(cfg: Config, activity: Activity, base: Path, today: date) -> list[Idea]:
    """The pure part of the pipeline: activity + files in, ideas out."""
    notes = context.recent_notes(
        context.parse_notes(context.read_optional(cfg.notes_file, base)), today, cfg.days
    )
    log = context.parse_post_log(context.read_optional(cfg.post_log_file, base))
    summaries = filter.summarize(activity)
    candidates = rank.build_candidates(cfg, summaries, notes, today)
    chosen = rank.select(cfg, candidates, log, today)
    return build_ideas(cfg, chosen, get_provider(cfg))


def run(args: argparse.Namespace) -> int:
    try:
        cfg = load_config(args.config)
    except ConfigError as exc:
        print(f"config error: {exc}", file=sys.stderr)
        return 2
    base = Path(args.config).resolve().parent
    today = date.fromisoformat(args.today) if args.today else date.today()
    until = datetime.combine(today, time.max, tzinfo=UTC)
    since = until - timedelta(days=cfg.days)

    if args.activity_file:
        activity = load_activity(Path(args.activity_file), since, until)
    else:
        token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
        collector = GitHubCollector.create(cfg.github_user, token)
        try:
            activity = collector.collect(since, until, cfg.repos or None)
        except httpx.HTTPStatusError as exc:
            print(
                f"GitHub API error {exc.response.status_code} for {exc.request.url.path}. "
                "Check the token's permissions, or list repos explicitly in devlog.yml.",
                file=sys.stderr,
            )
            return 1
    print(
        f"collected {len(activity.commits)} commits and "
        f"{len(activity.pull_requests)} merged PRs since {since.date()}"
    )

    ideas = plan_ideas(cfg, activity, base, today)
    markdown = render.ideas_markdown(ideas, today, cfg.language)

    if args.dry_run:
        print(markdown)
        return 0

    out_dir = base / cfg.output_dir
    for path in render.write_files(ideas, today, cfg.language, out_dir):
        print(f"wrote {path.relative_to(base)}")
    write_job_summary(markdown)

    settings = EmailSettings.from_env()
    if settings and not args.no_email:
        title = render.LABELS[cfg.language]["title"]
        msg = build_message(
            settings,
            f"{title} {today.isoformat()}",
            render.email_html(ideas, today, cfg.language),
            markdown,
        )
        send_email(settings, msg)
        print("email sent")
    else:
        print("email skipped (no SMTP_USER/SMTP_PASSWORD, or --no-email)")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="devlog")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("run", help="collect activity and produce post ideas")
    p.add_argument("--config", default="devlog.yml")
    p.add_argument("--dry-run", action="store_true", help="print only, write and send nothing")
    p.add_argument("--no-email", action="store_true")
    p.add_argument("--today", help="override today's date (YYYY-MM-DD)")
    p.add_argument("--activity-file", help="read activity from JSON instead of GitHub")
    args = parser.parse_args(argv)
    return run(args)


if __name__ == "__main__":
    raise SystemExit(main())
