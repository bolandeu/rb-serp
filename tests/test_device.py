"""Tests for --device (desktop | mobile | tablet) across models, providers, cache key, and CLI."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from rb_serp.core.models import PageRequest, SearchParams
from rb_serp.providers.xmlriver import XmlRiverProvider
from rb_serp.providers.xmlstock import XmlStockProvider


def test_device_validation_and_cache_region_key() -> None:
    req_mobile = PageRequest(query="seo", engine="yandex", page=0, yandex_lr=213, device="mobile")
    req_desktop = PageRequest(query="seo", engine="yandex", page=0, yandex_lr=213, device="desktop")
    req_tablet = PageRequest(query="seo", engine="google", page=0, google_loc="1011969", device="tablet")

    assert req_mobile.region == "213"
    assert req_desktop.region == "213:desktop"
    assert req_tablet.region == "1011969:tablet"

    with pytest.raises(ValidationError):
        PageRequest(query="seo", engine="yandex", page=0, device="smartwatch")

    params = SearchParams(query="seo", device="desktop")
    assert params.device == "desktop"
    with pytest.raises(ValidationError):
        SearchParams(query="seo", device="tv")


def test_providers_forward_device_param() -> None:
    cred = {"user": "u", "token": "t"}
    river = XmlRiverProvider(credential=cred)
    stock = XmlStockProvider(credential=cred)

    req_ya = PageRequest(query="seo", engine="yandex", page=0, device="desktop")
    assert river._build_params(req_ya)["device"] == "desktop"
    assert stock._build_params(req_ya)["device"] == "desktop"

    req_gg_desk = PageRequest(query="seo", engine="google", page=0, device="desktop")
    assert river._build_params(req_gg_desk)["device"] == "desktop"
    assert stock._build_params(req_gg_desk)["device"] == "desktop"

    req_gg_mob = PageRequest(query="seo", engine="google", page=0, device="mobile")
    assert "device" not in river._build_params(req_gg_mob)
    assert "device" not in stock._build_params(req_gg_mob)
