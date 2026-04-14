"""Tests for amazon_taxes.config — SP-API credential loading."""

from __future__ import annotations

import pytest

from amazon_taxes.config import REQUIRED_CREDENTIALS, DEFAULT_MARKETPLACE_ID, load_credentials


class TestEnvVarLoading:
    def test_loads_all_required_vars(self, monkeypatch) -> None:
        for var in REQUIRED_CREDENTIALS:
            monkeypatch.setenv(var, f"test_{var}")
        creds = load_credentials()
        for var in REQUIRED_CREDENTIALS:
            assert creds[var] == f"test_{var}"

    def test_missing_credential_raises_error(self, monkeypatch) -> None:
        # Prevent load_dotenv from reading .env file
        monkeypatch.setattr("amazon_taxes.config.load_dotenv", lambda: None)
        # Clear all credentials, then set all but the last one
        for var in REQUIRED_CREDENTIALS:
            monkeypatch.delenv(var, raising=False)
        for var in REQUIRED_CREDENTIALS[:-1]:
            monkeypatch.setenv(var, "test_value")
        with pytest.raises(SystemExit, match="Missing required SP-API credentials"):
            load_credentials()

    def test_default_marketplace_id(self, monkeypatch) -> None:
        for var in REQUIRED_CREDENTIALS:
            monkeypatch.setenv(var, "test_value")
        monkeypatch.delenv("SP_API_MARKETPLACE_ID", raising=False)
        creds = load_credentials()
        assert creds["SP_API_MARKETPLACE_ID"] == DEFAULT_MARKETPLACE_ID

    def test_custom_marketplace_id(self, monkeypatch) -> None:
        for var in REQUIRED_CREDENTIALS:
            monkeypatch.setenv(var, "test_value")
        monkeypatch.setenv("SP_API_MARKETPLACE_ID", "CUSTOM_ID")
        creds = load_credentials()
        assert creds["SP_API_MARKETPLACE_ID"] == "CUSTOM_ID"
