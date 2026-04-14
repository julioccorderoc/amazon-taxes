"""SP-API credential loading and shared configuration."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

REQUIRED_CREDENTIALS = [
    "SP_API_REFRESH_TOKEN",
    "SP_API_LWA_APP_ID",
    "SP_API_LWA_CLIENT_SECRET",
    "SP_API_AWS_ACCESS_KEY",
    "SP_API_AWS_SECRET_KEY",
    "SP_API_ROLE_ARN",
]

DEFAULT_MARKETPLACE_ID = "ATVPDKIKX0DER"

DATA_DIR = Path("data")


def get_cache_path(period_str: str) -> Path:
    """Return cache file path for a period's normalized CSV."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    return DATA_DIR / f"sales_tax_{period_str}.csv"


def is_cached(period_str: str) -> bool:
    """Check if cached normalized CSV exists for the given period."""
    return get_cache_path(period_str).is_file()


def load_credentials() -> dict[str, str]:
    """Load SP-API credentials from environment variables."""
    load_dotenv()

    missing = [var for var in REQUIRED_CREDENTIALS if not os.environ.get(var)]
    if missing:
        raise SystemExit(
            f"Missing required SP-API credentials: {', '.join(missing)}"
        )

    creds = {var: os.environ[var] for var in REQUIRED_CREDENTIALS}
    creds["SP_API_MARKETPLACE_ID"] = os.environ.get(
        "SP_API_MARKETPLACE_ID", DEFAULT_MARKETPLACE_ID
    )
    return creds
