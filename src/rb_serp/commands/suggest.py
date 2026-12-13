"""Команда `serp suggest`: сбор поисковых подсказок Яндекса, Google и YouTube."""

from __future__ import annotations

from enum import StrEnum

import typer
from rb_keys import norm_query

from .. import output
from ..providers.suggest import SUGGEST_ENGINES, fetch_suggestions


class SuggestEngine(StrEnum):
    yandex = "yandex"
    google = "google"
    youtube = "youtube"
    all = "all"


def _render_suggest(payload: dict) -> None:
    for row in payload["results"]:
        output.human.echo(f"[{row['engine']}] {row['query']} → {len(row['suggestions'])} подсказок")
        for s in row["suggestions"]:
            output.human.echo(f"  - {s}")


@output.guard
def suggest(
    ctx: typer.Context,
    queries: list[str] = typer.Argument(..., help="Один или несколько базовых запросов."),
    engine: SuggestEngine = typer.Option(
        SuggestEngine.yandex, "--engine", "-e", help="Источник подсказок: yandex, google, youtube, all."
    ),
    lang: str = typer.Option("ru", "--lang", help="Язык подсказок (например ru, en)."),
    region: str = typer.Option("213", "--region", "-r", help="Регион для Яндекса (lr, по умолчанию 213=Москва)."),
    json_output: bool = output.JsonOption,
    quiet: bool = output.QuietOption,
) -> None:
    """Сбор поисковых подсказок (autocomplete) из Яндекса, Google и YouTube.

    Бесплатно и без API-ключей: возвращает список подсказок с нормализацией через rb-keys.

    \b
    Example: serp suggest "купить диван" --engine yandex --json
             serp suggest "seo" --engine all --json
    """
    engines = list(SUGGEST_ENGINES) if engine is SuggestEngine.all else [engine.value]
    rows: list[dict] = []
    unique_norm: list[str] = []
    seen: set[str] = set()
    for query in queries:
        for eng in engines:
            suggestions = fetch_suggestions(query, engine=eng, lang=lang, region=region)
            rows.append({"query": query, "engine": eng, "count": len(suggestions), "suggestions": suggestions})
            for item in suggestions:
                nk = norm_query(item) or item.lower()
                if nk not in seen:
                    seen.add(nk)
                    unique_norm.append(item)
    payload = {"count": len(unique_norm), "unique": unique_norm, "results": rows}
    output.emit_success(ctx, payload, render_human=_render_suggest)
