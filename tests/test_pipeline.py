"""Tests for amazon_taxes.pipeline — unified TaxPipeline interface."""

from __future__ import annotations

from pathlib import Path

import pytest

from amazon_taxes.pipeline import TaxPipeline, TaxReport


class TestIngest:
    def test_ingest_local_csv(self, tmp_path: Path) -> None:
        fixture = Path(__file__).parent / "fixtures" / "sample_manual_report.csv"
        pipeline = TaxPipeline(data_dir=tmp_path)
        path = pipeline.ingest(fixture, "Q1-2026")
        assert path.is_file()
        assert path.name == "sales_tax_Q1-2026.csv"

    def test_ingest_local_tsv(self, tmp_path: Path) -> None:
        fixture = Path(__file__).parent / "fixtures" / "sample_tax_report.tsv"
        pipeline = TaxPipeline(data_dir=tmp_path)
        path = pipeline.ingest(fixture, "Q1-2026")
        assert path.is_file()

    def test_ingest_uses_cache(self, tmp_path: Path) -> None:
        fixture = Path(__file__).parent / "fixtures" / "sample_tax_report.tsv"
        pipeline = TaxPipeline(data_dir=tmp_path)
        path1 = pipeline.ingest(fixture, "Q1-2026")
        mtime1 = path1.stat().st_mtime
        path2 = pipeline.ingest(fixture, "Q1-2026")
        assert path1 == path2
        assert path2.stat().st_mtime == mtime1  # file not rewritten

    def test_ingest_force_overwrites(self, tmp_path: Path) -> None:
        fixture = Path(__file__).parent / "fixtures" / "sample_tax_report.tsv"
        pipeline = TaxPipeline(data_dir=tmp_path)
        pipeline.ingest(fixture, "Q1-2026")
        path = pipeline.ingest(fixture, "Q1-2026", force=True)
        assert path.is_file()

    def test_ingest_invalid_period_raises(self, tmp_path: Path) -> None:
        fixture = Path(__file__).parent / "fixtures" / "sample_tax_report.tsv"
        pipeline = TaxPipeline(data_dir=tmp_path)
        with pytest.raises(ValueError):
            pipeline.ingest(fixture, "garbage")

    def test_ingest_sp_api_without_fetcher_raises(self, tmp_path: Path) -> None:
        pipeline = TaxPipeline(data_dir=tmp_path)
        with pytest.raises(ValueError, match="No ReportFetcher"):
            pipeline.ingest("sp-api", "Q1-2026")

    def test_ingest_empty_report_warns(self, tmp_path: Path) -> None:
        """A report that normalizes to zero rows must warn, not look like success."""
        header_only = tmp_path / "empty.tsv"
        header_only.write_text(
            "order-id\torder-date\tship-to-state\titem-price\t"
            "marketplace-facilitator-tax\ttax-collection-model\n"
        )
        msgs: list[str] = []
        pipeline = TaxPipeline(data_dir=tmp_path, on_progress=msgs.append)
        pipeline.ingest(header_only, "Q1-2026")
        assert any("WARNING" in m and "0" in m for m in msgs)

    def test_ingest_progress_callback(self, tmp_path: Path) -> None:
        fixture = Path(__file__).parent / "fixtures" / "sample_tax_report.tsv"
        msgs: list[str] = []
        pipeline = TaxPipeline(data_dir=tmp_path, on_progress=msgs.append)
        pipeline.ingest(fixture, "Q1-2026")
        assert any("Saved" in m for m in msgs)


class TestReport:
    def test_report_from_cached_data(self, tmp_path: Path) -> None:
        fixture = Path(__file__).parent / "fixtures" / "sample_tax_report.tsv"
        pipeline = TaxPipeline(data_dir=tmp_path)
        pipeline.ingest(fixture, "Q1-2026")
        result = pipeline.report("Q1-2026", ["WA"])
        assert isinstance(result, TaxReport)
        assert "WA" in result.data["state"].values

    def test_report_missing_cache_raises(self, tmp_path: Path) -> None:
        pipeline = TaxPipeline(data_dir=tmp_path)
        with pytest.raises(FileNotFoundError):
            pipeline.report("Q1-2026", ["WA"])

    def test_report_as_table(self, tmp_path: Path) -> None:
        fixture = Path(__file__).parent / "fixtures" / "sample_tax_report.tsv"
        pipeline = TaxPipeline(data_dir=tmp_path)
        pipeline.ingest(fixture, "Q1-2026")
        result = pipeline.report("Q1-2026", ["WA"])
        table = result.as_table()
        assert "WA" in table
        assert "$" in table

    def test_report_as_csv(self, tmp_path: Path) -> None:
        fixture = Path(__file__).parent / "fixtures" / "sample_tax_report.tsv"
        pipeline = TaxPipeline(data_dir=tmp_path)
        pipeline.ingest(fixture, "Q1-2026")
        result = pipeline.report("Q1-2026", ["WA"])
        csv = result.as_csv()
        assert "state,period" in csv
        assert "WA" in csv

    def test_report_multiple_states(self, tmp_path: Path) -> None:
        fixture = Path(__file__).parent / "fixtures" / "sample_tax_report.tsv"
        pipeline = TaxPipeline(data_dir=tmp_path)
        pipeline.ingest(fixture, "Q1-2026")
        result = pipeline.report("Q1-2026", ["WA", "NC", "CA"])
        states = set(result.data["state"].values)
        assert states == {"WA", "NC", "CA"}
