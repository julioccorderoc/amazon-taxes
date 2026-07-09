"""Unified tax report pipeline — single entry point for all operations.

Hides: format detection, normalization, caching, period parsing,
aggregation, SP-API polling. Callers use `ingest()` and `report()`.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

import pandas as pd

from amazon_taxes.aggregator import Reconciliation, build_report
from amazon_taxes.loaders import load_and_normalize
from amazon_taxes.models import parse_period
from amazon_taxes.output import format_csv, format_table
from amazon_taxes.schema import Col

ProgressCallback = Callable[[str], None]
_NOOP: ProgressCallback = lambda msg: None


class ReportFetcher(Protocol):
    """Port: fetches raw report content from an external source."""

    def fetch(self, period_str: str) -> str:
        """Return raw report text (TSV content) for the given period."""
        ...


@dataclass(frozen=True)
class TaxReport:
    """Immutable result of a pipeline run."""

    data: pd.DataFrame
    period: str
    states: list[str] = field(default_factory=list)
    reconciliation: Reconciliation | None = None

    def as_table(self) -> str:
        return format_table(self.data, self.period)

    def as_csv(self) -> str:
        return format_csv(self.data, self.period)

    def write(self, path: str | Path) -> None:
        """Write the default table format to a file."""
        Path(path).write_text(self.as_table())


class TaxPipeline:
    """Single entry point for all tax report operations.

    Hides: file format detection, normalization, caching,
           period parsing, aggregation, SP-API polling.
    """

    def __init__(
        self,
        data_dir: Path = Path("data"),
        fetcher: ReportFetcher | None = None,
        on_progress: ProgressCallback = _NOOP,
    ) -> None:
        self._data_dir = data_dir
        self._fetcher = fetcher
        self._on_progress = on_progress

    def _cache_path(self, period_str: str) -> Path:
        self._data_dir.mkdir(parents=True, exist_ok=True)
        return self._data_dir / f"sales_tax_{period_str}.csv"

    def ingest(
        self,
        source: str | Path,
        period: str,
        *,
        force: bool = False,
    ) -> Path:
        """Normalize any supported source and cache it. Returns cache path.

        `source` can be:
          - A local file path (CSV or TSV, auto-detected)
          - The literal "sp-api" to pull from Amazon via the fetcher
        """
        parse_period(period)  # validate early
        cache_path = self._cache_path(period)

        if cache_path.is_file() and not force:
            self._on_progress(f"Using cached data: {cache_path}")
            return cache_path

        if str(source) == "sp-api":
            if self._fetcher is None:
                raise ValueError(
                    "No ReportFetcher configured. Pass a fetcher to TaxPipeline()."
                )
            raw_content = self._fetcher.fetch(period)
            # Write raw TSV, normalize, cache as CSV
            raw_path = cache_path.with_suffix(".tsv")
            raw_path.write_text(raw_content, encoding="utf-8")
            self._on_progress("Normalizing report...")
            from amazon_taxes.loaders import load_sp_api_tsv

            df = load_sp_api_tsv(raw_path)
            df.to_csv(cache_path, index=False)
            raw_path.unlink()
        else:
            self._on_progress(f"Reading {Path(source).name}...")
            df = load_and_normalize(Path(source))
            df.to_csv(cache_path, index=False)

        if len(df) == 0:
            self._on_progress(
                f"WARNING: report normalized to 0 order lines for {period}. "
                "Nothing to file — the source may be empty or the wrong format."
            )
        self._on_progress(f"Saved {len(df)} order lines to {cache_path}")
        return cache_path

    def report(
        self,
        period: str,
        states: list[str],
    ) -> TaxReport:
        """Generate a filing report from cached data."""
        cache_path = self._cache_path(period)
        if not cache_path.is_file():
            raise FileNotFoundError(
                f"No cached data for {period}. Call ingest() first."
            )
        df, recon = build_report(cache_path, period, states)
        return TaxReport(data=df, period=period, states=states, reconciliation=recon)
