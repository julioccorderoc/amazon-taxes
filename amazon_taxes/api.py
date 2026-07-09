from __future__ import annotations

import gzip
import time
import urllib.request
from collections.abc import Callable
from pathlib import Path

from sp_api.api import ReportsV2
from sp_api.base import Marketplaces
from sp_api.base.reportTypes import ReportType

from amazon_taxes.config import load_credentials, get_cache_path
from amazon_taxes.loaders import load_sp_api_tsv
from amazon_taxes.models import parse_period

ProgressCallback = Callable[[str], None]
_NOOP: ProgressCallback = lambda msg: None

_INITIAL_BACKOFF = 10
_MAX_BACKOFF = 300
_TIMEOUT = 1800


def _marketplace_for_id(
    marketplace_id: str,
    *,
    on_progress: ProgressCallback = _NOOP,
) -> Marketplaces:
    """Resolve a configured marketplace id to a Marketplaces member.

    Falls back to US with a visible warning rather than silently ignoring an
    unrecognized SP_API_MARKETPLACE_ID.
    """
    for market in Marketplaces:
        if getattr(market, "marketplace_id", None) == marketplace_id:
            return market
    on_progress(
        f"WARNING: unknown SP_API_MARKETPLACE_ID {marketplace_id!r}; "
        "defaulting to US."
    )
    return Marketplaces.US


def _build_client(
    credentials: dict[str, str],
    *,
    on_progress: ProgressCallback = _NOOP,
) -> ReportsV2:
    marketplace = _marketplace_for_id(
        credentials.get("SP_API_MARKETPLACE_ID", ""),
        on_progress=on_progress,
    )
    return ReportsV2(
        refresh_token=credentials["SP_API_REFRESH_TOKEN"],
        lwa_app_id=credentials["SP_API_LWA_APP_ID"],
        lwa_client_secret=credentials["SP_API_LWA_CLIENT_SECRET"],
        aws_access_key=credentials["SP_API_AWS_ACCESS_KEY"],
        aws_secret_key=credentials["SP_API_AWS_SECRET_KEY"],
        role_arn=credentials["SP_API_ROLE_ARN"],
        marketplace=marketplace,
    )


def fetch_report(
    period_str: str,
    force: bool = False,
    *,
    on_progress: ProgressCallback = _NOOP,
) -> Path:
    """Fetch tax report from SP-API, cache as CSV, return path."""
    cache_path = get_cache_path(period_str)

    if cache_path.is_file() and not force:
        on_progress(f"Using cached report: {cache_path}")
        return cache_path

    start_date, end_date = parse_period(period_str)
    credentials = load_credentials()
    client = _build_client(credentials, on_progress=on_progress)

    on_progress(f"Requesting report for {period_str} ({start_date} to {end_date})...")
    response = client.create_report(
        reportType=ReportType.GET_FLAT_FILE_SALES_TAX_DATA,
        dataStartTime=start_date.isoformat(),
        dataEndTime=end_date.isoformat(),
    )
    report_id = response.payload["reportId"]
    on_progress(f"Report requested: {report_id}")

    # Poll with exponential backoff
    backoff = _INITIAL_BACKOFF
    elapsed = 0
    while elapsed < _TIMEOUT:
        on_progress(f"Polling report status (waited {elapsed}s)...")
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

    on_progress("Downloading report document...")
    doc_response = client.get_report_document(document_id)
    payload = doc_response.payload

    # Handle both inline content (older library) and URL-based download (newer library)
    if payload.get("document"):
        content = payload["document"]
    elif payload.get("url"):
        url = payload["url"]
        on_progress("Downloading from URL...")
        with urllib.request.urlopen(url) as resp:
            raw_bytes = resp.read()
        if payload.get("compressionAlgorithm") == "GZIP":
            raw_bytes = gzip.decompress(raw_bytes)
        content = raw_bytes.decode("utf-8")
    else:
        raise SystemExit(
            "Report document response contains neither 'document' nor 'url'. "
            f"Payload keys: {list(payload.keys())}"
        )

    # Save raw TSV temporarily, normalize, then save as CSV
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    raw_path = cache_path.with_suffix(".tsv")
    raw_path.write_text(content, encoding="utf-8")

    on_progress("Normalizing report...")
    df = load_sp_api_tsv(raw_path)
    df.to_csv(cache_path, index=False)
    raw_path.unlink()
    if len(df) == 0:
        on_progress(
            f"WARNING: SP-API report for {period_str} contained 0 order lines. "
            "Verify the date range and marketplace before filing."
        )
    on_progress(f"Report saved to {cache_path} ({len(df)} order lines)")

    return cache_path
