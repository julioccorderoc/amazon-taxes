"""Tests for amazon_taxes.api — marketplace resolution.

Network-dependent report fetching is not exercised here; these cover the pure
helper that maps a configured marketplace id to an SP-API Marketplaces member.
"""

from __future__ import annotations

from sp_api.base import Marketplaces

from amazon_taxes.api import _marketplace_for_id


class TestMarketplaceForId:
    def test_us_id_maps_to_us(self) -> None:
        assert _marketplace_for_id(Marketplaces.US.marketplace_id) == Marketplaces.US

    def test_canada_id_maps_to_canada(self) -> None:
        assert _marketplace_for_id(Marketplaces.CA.marketplace_id) == Marketplaces.CA

    def test_unknown_id_defaults_to_us_with_warning(self) -> None:
        msgs: list[str] = []
        result = _marketplace_for_id("NOT-A-REAL-ID", on_progress=msgs.append)
        assert result == Marketplaces.US
        assert any("WARNING" in m for m in msgs)
