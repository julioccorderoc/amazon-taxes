"""Tests for amazon_taxes.loaders — format detection and normalization."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from amazon_taxes.loaders import (
    NORMALIZED_COLUMNS,
    detect_format,
    load_and_normalize,
    load_manual_csv,
    load_sp_api_tsv,
)


class TestDetectFormat:
    def test_detects_manual_csv(self, sample_csv_path: Path) -> None:
        assert detect_format(sample_csv_path) == "manual_csv"

    def test_detects_sp_api_tsv(self, sample_tsv_path: Path) -> None:
        assert detect_format(sample_tsv_path) == "sp_api_tsv"

    def test_unknown_format_raises(self, tmp_path: Path) -> None:
        bad_file = tmp_path / "bad.txt"
        bad_file.write_text("col1,col2,col3\n1,2,3\n")
        with pytest.raises(ValueError, match="Unrecognized report format"):
            detect_format(bad_file)


class TestLoadManualCsv:
    def test_output_has_normalized_columns(self, normalized_csv_df: pd.DataFrame) -> None:
        assert list(normalized_csv_df.columns) == NORMALIZED_COLUMNS

    def test_filters_to_state_level_only(self, normalized_csv_df: pd.DataFrame) -> None:
        # 3 orders (WA, CA, NC), each producing 1 normalized row
        assert len(normalized_csv_df) == 3

    def test_wa_gross_sales(self, normalized_csv_df: pd.DataFrame) -> None:
        wa = normalized_csv_df[normalized_csv_df["ship_to_state"] == "WA"]
        assert len(wa) == 1
        assert abs(wa.iloc[0]["gross_sales"] - 29.95) < 0.01

    def test_wa_tax_collected(self, normalized_csv_df: pd.DataFrame) -> None:
        wa = normalized_csv_df[normalized_csv_df["ship_to_state"] == "WA"]
        assert abs(wa.iloc[0]["tax_collected_marketplace"] - 2.97) < 0.01

    def test_nc_gross_sales(self, normalized_csv_df: pd.DataFrame) -> None:
        nc = normalized_csv_df[normalized_csv_df["ship_to_state"] == "NC"]
        assert len(nc) == 1
        assert abs(nc.iloc[0]["gross_sales"] - 18.95) < 0.01

    def test_tax_collection_model(self, normalized_csv_df: pd.DataFrame) -> None:
        assert (normalized_csv_df["tax_collection_model"] == "MarketplaceFacilitator").all()


class TestLoadSpApiTsv:
    def test_output_has_normalized_columns(self, normalized_tsv_df: pd.DataFrame) -> None:
        assert list(normalized_tsv_df.columns) == NORMALIZED_COLUMNS

    def test_row_count_matches_fixture(self, normalized_tsv_df: pd.DataFrame) -> None:
        # 20 data rows in the fixture (after header, excluding CA/TX non-filing)
        # All 20 rows should be present (filtering is aggregator's job)
        assert len(normalized_tsv_df) == 20

    def test_gross_sales_combines_item_and_shipping(self, normalized_tsv_df: pd.DataFrame) -> None:
        # Total item-price=$1500.00, shipping-price=$115.90 across all rows
        total_gross = normalized_tsv_df["gross_sales"].sum()
        assert abs(total_gross - 1615.90) < 0.01


class TestLoadAndNormalize:
    def test_auto_detects_csv(self, sample_csv_path: Path) -> None:
        df = load_and_normalize(sample_csv_path)
        assert list(df.columns) == NORMALIZED_COLUMNS
        assert len(df) == 3  # WA, CA, NC

    def test_auto_detects_tsv(self, sample_tsv_path: Path) -> None:
        df = load_and_normalize(sample_tsv_path)
        assert list(df.columns) == NORMALIZED_COLUMNS
        assert len(df) == 20
