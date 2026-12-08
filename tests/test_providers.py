import json

import httpx
import pytest

from devlog.models import Candidate, Pillar
from devlog.providers.openai_compat import OpenAICompatProvider, parse_versions
from devlog.providers.template import TemplateProvider

CAND = Candidate(
    pillar="Godot RPG",
    topic="RPG-3D-Game: enemy AI",
    evidence=["Enemy AI: chase and patrol states", "fix enemies stuck on stairs"],
)
PILLAR = Pillar(name="Godot RPG", hashtags=("#Godot", "#GameDev"))


@pytest.mark.parametrize("language,marker", [("he", "[להשלים:"), ("en", "[TODO:")])
def test_template_drafts(language: str, marker: str) -> None:
    drafts = TemplateProvider().write_drafts(CAND, PILLAR, language, count=2)
    assert len(drafts) == 2
    assert drafts[0].hook != drafts[1].hook
    assert "Enemy AI: chase and patrol states" in drafts[0].body
    assert marker in drafts[0].body  # missing facts are left for the user
    assert drafts[0].hashtags[:2] == ["#Godot", "#GameDev"]
    assert 3 <= len(drafts[0].hashtags) <= 5


def _reply(content: str) -> httpx.Response:
    return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})


def test_openai_compat_parses_json_reply() -> None:
    payload = {
        "versions": [
            {"hook": "H1", "body": "B1", "cta": "", "hashtags": ["Godot"]},
            {"hook": "H2", "body": "B2", "hashtags": []},
        ]
    }
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["auth"] = request.headers.get("authorization")
        seen["body"] = json.loads(request.content)
        return _reply("Sure!\n```json\n" + json.dumps(payload) + "\n```")

    p = OpenAICompatProvider(
        "https://llm.test/v1",
        "m",
        "key",
        TemplateProvider(),
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    drafts = p.write_drafts(CAND, PILLAR, "he")
    assert [d.hook for d in drafts] == ["H1", "H2"]
    assert drafts[0].hashtags == ["#Godot"]
    assert drafts[1].hashtags  # filled from pillar defaults
    assert seen["auth"] == "Bearer key"
    assert "chase and patrol" in seen["body"]["messages"][1]["content"]


def test_openai_compat_falls_back_to_templates() -> None:
    client = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(500)))
    p = OpenAICompatProvider("https://llm.test/v1", "m", "", TemplateProvider(), client=client)
    drafts = p.write_drafts(CAND, PILLAR, "en")
    assert len(drafts) == 2
    assert "LLM failed" in drafts[0].warnings[0]


def test_parse_versions_rejects_garbage() -> None:
    with pytest.raises(ValueError):
        parse_versions("no json here")
