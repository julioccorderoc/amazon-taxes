"""Tests for amazon_taxes.schema — column name contracts."""

from __future__ import annotations

from amazon_taxes.schema import (
    NORMALIZED_COLUMNS,
    REPORT_COLUMNS,
    CSV_COLUMNS,
    Col,
    TaxModel,
)


class TestSchemaConstants:
    def test_normalized_columns_count(self) -> None:
        assert len(NORMALIZED_COLUMNS) == 6

    def test_report_columns_count(self) -> None:
        assert len(REPORT_COLUMNS) == 6

    def test_csv_columns_includes_period(self) -> None:
        assert Col.PERIOD in CSV_COLUMNS
        assert len(CSV_COLUMNS) == 7

    def test_strenum_values_are_strings(self) -> None:
        assert Col.GROSS_SALES == "gross_sales"
        assert TaxModel.MARKETPLACE_FACILITATOR == "MarketplaceFacilitator"

    def test_no_duplicate_columns(self) -> None:
        assert len(NORMALIZED_COLUMNS) == len(set(NORMALIZED_COLUMNS))
        assert len(REPORT_COLUMNS) == len(set(REPORT_COLUMNS))
        assert len(CSV_COLUMNS) == len(set(CSV_COLUMNS))
