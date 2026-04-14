"""Tests for amazon_taxes.output — CSV and rich table formatters."""

from __future__ import annotations

import pandas as pd
import pytest

from amazon_taxes.output import format_csv, format_table, write_output


@pytest.fixture
def sample_report() -> pd.DataFrame:
    """A small aggregated report DataFrame for formatter tests."""
    return pd.DataFrame({
        "state": ["WA", "NC"],
        "gross_sales": [105.99, 57.99],
        "exempt_sales": [0.0, 0.0],
        "taxable_sales": [105.99, 57.99],
        "tax_collected_marketplace": [10.07, 4.06],
        "tax_owed": [0.0, 0.0],
        "period": ["2026-03", "2026-03"],
    })


class TestCsvOutput:
    def test_csv_column_headers(self, sample_report: pd.DataFrame) -> None:
        csv_str = format_csv(sample_report, "2026-03")
        header = csv_str.split("\n")[0]
        assert header == "state,period,gross_sales,exempt_sales,taxable_sales,tax_collected_marketplace,tax_owed"

    def test_csv_values_formatted(self, sample_report: pd.DataFrame) -> None:
        csv_str = format_csv(sample_report, "2026-03")
        lines = csv_str.strip().split("\n")
        assert len(lines) == 3  # header + 2 data rows
        assert "WA,2026-03,105.99,0.00,105.99,10.07,0.00" in lines[1]

    def test_csv_writes_to_file(self, sample_report: pd.DataFrame, tmp_path) -> None:
        out_path = str(tmp_path / "test.csv")
        content = format_csv(sample_report, "2026-03")
        write_output(content, out_path)
        with open(out_path) as f:
            assert "state,period" in f.read()


class TestRichTableOutput:
    def test_table_contains_state_names(self, sample_report: pd.DataFrame) -> None:
        table_str = format_table(sample_report, "2026-03")
        assert "WA" in table_str
        assert "NC" in table_str

    def test_table_contains_totals(self, sample_report: pd.DataFrame) -> None:
        table_str = format_table(sample_report, "2026-03")
        assert "TOTAL" in table_str

    def test_table_formats_currency(self, sample_report: pd.DataFrame) -> None:
        table_str = format_table(sample_report, "2026-03")
        assert "$105.99" in table_str
        assert "$10.07" in table_str
