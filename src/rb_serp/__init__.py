"""serp — поисковая выдача Yandex/Google через SERP-провайдеров: библиотека и CLI."""

from .core.client import SerpClient
from .core.errors import AuthRequired, CliError, ProviderError
from .core.models import SearchParams, SerpResult
from .providers.suggest import fetch_suggestions

__all__ = ["AuthRequired", "CliError", "ProviderError", "SearchParams", "SerpClient", "SerpResult", "fetch_suggestions"]
