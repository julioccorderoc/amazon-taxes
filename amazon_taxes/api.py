from __future__ import annotations

import time
from pathlib import Path

import click
from sp_api.api import ReportsV2
from sp_api.base import Marketplaces
from sp_api.base.reportTypes import ReportType

from amazon_taxes.config import load_credentials
from amazon_taxes.loaders import load_sp_api_tsv
from amazon_taxes.models import parse_period

DATA_DIR = Path("data")

_INITIAL_BACKOFF = 10
_MAX_BACKOFF = 300
_TIMEOUT = 1800


def get_cache_path(period_str: str) -> Path:
    """Return cache file path for a period's normalized CSV."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    return DATA_DIR / f"sales_tax_{period_str}.csv"


def is_cached(period_str: str) -> bool:
    """Check if cached normalized CSV exists for the given period."""
    return get_cache_path(period_str).is_file()


def _build_client(credentials: dict[str, str]) -> ReportsV2:
    return ReportsV2(
        refresh_token=credentials["SP_API_REFRESH_TOKEN"],
        lwa_app_id=credentials["SP_API_LWA_APP_ID"],
        lwa_client_secret=credentials["SP_API_LWA_CLIENT_SECRET"],
        aws_access_key=credentials["SP_API_AWS_ACCESS_KEY"],
        aws_secret_key=credentials["SP_API_AWS_SECRET_KEY"],
        role_arn=credentials["SP_API_ROLE_ARN"],
        marketplace=Marketplaces.US,
    )


def fetch_report(period_str: str, force: bool = False) -> Path:
    """Fetch tax report from SP-API, cache as TSV, return path."""
    cache_path = get_cache_path(period_str)

    if cache_path.is_file() and not force:
        click.echo(f"Using cached report: {cache_path}")
        return cache_path

    start_date, end_date = parse_period(period_str)
    credentials = load_credentials()
    client = _build_client(credentials)

    click.echo(f"Requesting report for {period_str} ({start_date} to {end_date})...")
    response = client.create_report(
        reportType=ReportType.GET_FLAT_FILE_SALES_TAX_DATA,
        dataStartTime=start_date.isoformat(),
        dataEndTime=end_date.isoformat(),
    )
    report_id = response.payload["reportId"]
    click.echo(f"Report requested: {report_id}")

    # Poll with exponential backoff
    backoff = _INITIAL_BACKOFF
    elapsed = 0
    while elapsed < _TIMEOUT:
        click.echo(f"Polling report status (waited {elapsed}s)...")
        status_response = client.get_report(report_id)
        status = status_response.payload.get("processingStatus", "")

        if status == "DONE":
            document_id = status_response.payload["reportDocumentId"]
            break
        if status in ("CANCELLED", "FATAL"):
            raise SystemExit(f"Report {report_id} failed with status: {status}")

        time.sleep(backoff)
        elapsed += backoff
        backoff = min(backoff * 2, _MAX_BACKOFF)
    else:
        raise SystemExit(
            f"Report {report_id} timed out after {_TIMEOUT}s"
        )

    click.echo("Downloading report document...")
    doc_response = client.get_report_document(document_id)
    content = doc_response.payload.get("document", "")

    # Save raw TSV temporarily, normalize, then save as CSV
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    raw_path = cache_path.with_suffix(".tsv")
    raw_path.write_text(content, encoding="utf-8")

    click.echo("Normalizing report...")
    df = load_sp_api_tsv(raw_path)
    df.to_csv(cache_path, index=False)
    raw_path.unlink()
    click.echo(f"Report saved to {cache_path} ({len(df)} order lines)")

    return cache_path
