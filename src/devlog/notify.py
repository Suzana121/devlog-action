"""Deliver results: SMTP email and the GitHub Actions job summary."""

from __future__ import annotations

import os
import smtplib
import ssl
from email.message import EmailMessage
from pathlib import Path


class EmailSettings:
    def __init__(self, host: str, port: int, user: str, password: str, to: str) -> None:
        self.host, self.port, self.user, self.password, self.to = host, port, user, password, to

    @classmethod
    def from_env(cls) -> EmailSettings | None:
        user = os.environ.get("SMTP_USER", "")
        password = os.environ.get("SMTP_PASSWORD", "")
        if not user or not password:
            return None
        return cls(
            host=os.environ.get("SMTP_HOST", "smtp.gmail.com"),
            port=int(os.environ.get("SMTP_PORT", "465")),
            user=user,
            password=password,
            to=os.environ.get("EMAIL_TO") or user,
        )


def build_message(settings: EmailSettings, subject: str, html: str, text: str) -> EmailMessage:
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = settings.user
    msg["To"] = settings.to
    msg.set_content(text)
    msg.add_alternative(html, subtype="html")
    return msg


def send_email(settings: EmailSettings, msg: EmailMessage) -> None:
    context = ssl.create_default_context()
    with smtplib.SMTP_SSL(settings.host, settings.port, context=context) as smtp:
        smtp.login(settings.user, settings.password)
        smtp.send_message(msg)


def write_job_summary(markdown: str) -> bool:
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not path:
        return False
    with Path(path).open("a", encoding="utf-8") as f:
        f.write(markdown + "\n")
    return True
