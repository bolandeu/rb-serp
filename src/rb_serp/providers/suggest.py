"""Поисковые подсказки (autocomplete) Яндекса, Google и YouTube — без API-ключей."""

from __future__ import annotations

from typing import Any

import httpx

from ..core.errors import InvalidArguments, ProviderError

__all__ = ["SUGGEST_ENGINES", "fetch_suggestions"]

SUGGEST_ENGINES = ("yandex", "google", "youtube")

_YANDEX_URL = "https://suggest.yandex.ru/suggest-ya.cgi"
_GOOGLE_URL = "https://suggestqueries.google.com/complete/search"


def _parse_suggestions(payload: Any) -> list[str]:
    """Extract suggestion strings from Yandex v=4 or Google Firefox suggest JSON arrays."""
    if not isinstance(payload, list) or len(payload) < 2 or not isinstance(payload[1], list):
        return []
    out: list[str] = []
    seen: set[str] = set()
    for item in payload[1]:
        text = ""
        if isinstance(item, str):
            text = item.strip()
        elif isinstance(item, list) and item:
            # Yandex v=4 sometimes returns ["fact", "phrase", ...] or ["phrase", ...]
            for part in item:
                if isinstance(part, str) and part.strip() and part.strip() not in {"fact", "nav", "tpah"}:
                    text = part.strip()
                    break
        if text and text.lower() not in seen:
            seen.add(text.lower())
            out.append(text)
    return out


def fetch_suggestions(
    query: str,
    *,
    engine: str = "yandex",
    lang: str = "ru",
    region: str = "213",
    timeout: float = 15.0,
    transport: httpx.BaseTransport | None = None,
) -> list[str]:
    """Fetch autocomplete suggestions for `query` from Yandex, Google, or YouTube."""
    eng = engine.strip().lower()
    if eng not in SUGGEST_ENGINES:
        raise InvalidArguments(f"Неизвестный engine '{engine}': доступно {', '.join(SUGGEST_ENGINES)}")

    if eng == "yandex":
        url = _YANDEX_URL
        params: dict[str, Any] = {"part": query, "v": "4", "lr": region, "uil": lang}
    elif eng == "google":
        url = _GOOGLE_URL
        params = {"client": "firefox", "hl": lang, "q": query}
    else:
        url = _GOOGLE_URL
        params = {"client": "firefox", "ds": "yt", "hl": lang, "q": query}

    try:
        with httpx.Client(transport=transport, timeout=timeout, follow_redirects=True) as client:
            resp = client.get(url, params=params)
    except httpx.HTTPError as exc:
        raise ProviderError(f"suggest:{eng}", f"сетевая ошибка ({type(exc).__name__})") from exc

    if resp.status_code >= 400:
        raise ProviderError(f"suggest:{eng}", f"HTTP {resp.status_code}")
    try:
        data = resp.json()
    except ValueError as exc:
        raise ProviderError(f"suggest:{eng}", "невалидный JSON в ответе подсказок") from exc
    return _parse_suggestions(data)
