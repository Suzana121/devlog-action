"""Text providers: turn a candidate into post drafts."""

from __future__ import annotations

import os

from devlog.config import Config
from devlog.providers.base import Provider
from devlog.providers.openai_compat import OpenAICompatProvider
from devlog.providers.template import TemplateProvider


def get_provider(cfg: Config) -> Provider:
    if cfg.provider == "template":
        return TemplateProvider()
    if cfg.provider == "openai-compatible":
        key = os.environ.get("LLM_API_KEY", "")
        if not cfg.base_url or not cfg.model:
            raise ValueError("llm.base_url and llm.model are required for openai-compatible")
        return OpenAICompatProvider(
            base_url=cfg.base_url, model=cfg.model, api_key=key, fallback=TemplateProvider()
        )
    raise ValueError(f"unknown provider: {cfg.provider}")


__all__ = ["Provider", "TemplateProvider", "OpenAICompatProvider", "get_provider"]
