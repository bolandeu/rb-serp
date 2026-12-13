"""Tests for `serp suggest` (Yandex/Google/YouTube autocomplete) and `ai_overview` XML parsing."""

from __future__ import annotations

import httpx
import pytest

from rb_serp.core.errors import InvalidArguments, ProviderError
from rb_serp.core.serp_xml import parse_page
from rb_serp.providers.suggest import fetch_suggestions
from tests.test_cli import invoke, invoke_json


def test_fetch_suggestions_yandex_google_youtube() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if "yandex.ru" in request.url.host:
            return httpx.Response(200, json=["диван", ["диван купить", ["fact", "диван угловой"], "диван купить"]])
        if request.url.params.get("ds") == "yt":
            return httpx.Response(200, json=["диван", ["диван своими руками"]])
        return httpx.Response(200, json=["диван", ["диван москва", "диван недорого"]])

    transport = httpx.MockTransport(handler)
    ya = fetch_suggestions("диван", engine="yandex", transport=transport)
    assert ya == ["диван купить", "диван угловой"]

    gg = fetch_suggestions("диван", engine="google", transport=transport)
    assert gg == ["диван москва", "диван недорого"]

    yt = fetch_suggestions("диван", engine="youtube", transport=transport)
    assert yt == ["диван своими руками"]

    with pytest.raises(InvalidArguments):
        fetch_suggestions("диван", engine="bing", transport=transport)

    err_transport = httpx.MockTransport(lambda _r: httpx.Response(503))
    with pytest.raises(ProviderError):
        fetch_suggestions("диван", engine="yandex", transport=err_transport)


def test_parse_page_extracts_ai_overview() -> None:
    xml = """<?xml version="1.0" encoding="utf-8"?>
    <yandexsearch>
      <response>
        <found>100</found>
        <ai>
          <present>1</present>
          <text>GEO помогает сайтам попадать в ответы ИИ.</text>
          <sources>
            <item><url>https://example.ru/geo</url><title>Гайд по GEO</title></item>
          </sources>
        </ai>
      </response>
    </yandexsearch>"""
    page = parse_page(xml)
    assert page.ai_present is True
    assert page.ai_overview is not None
    assert "GEO" in page.ai_overview["text"]
    assert page.ai_overview["sources"][0]["domain"] == "example.ru"


def test_cli_suggest_command(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "rb_serp.commands.suggest.fetch_suggestions",
        lambda q, **kw: [f"{q} цена", f"{q} отзывы"],
    )
    code, payload = invoke_json("suggest", "диван", "--engine", "all")
    assert code == 0
    assert payload["count"] == 2
    assert len(payload["results"]) == 3

    human = invoke("suggest", "диван", "--engine", "yandex")
    assert human.exit_code == 0
    assert "диван цена" in human.stdout
