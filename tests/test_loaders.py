"""Tests for amazon_taxes.loaders — format detection and normalization."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from amazon_taxes.loaders import (
    coerce_numeric,
    detect_format,
    load_and_normalize,
    load_manual_csv,
    load_sp_api_tsv,
)
from amazon_taxes.schema import NORMALIZED_COLUMNS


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


class TestLoadManualCsvEdgeCases:
    def test_duplicate_state_rows_not_double_counted(self, tmp_path: Path) -> None:
        """If a CSV has two State-level rows for the same order, groupby sums them once per order+state."""
        csv_content = (
            "Order_ID,Order_Date,Ship_To_State,Jurisdiction_Level,"
            "Tax_Collection_Model,TaxExclusive_Selling_Price,Total_Tax_Collected_By_Amazon\n"
            "ORD-001,2026-03-01+00:00,WA,State,MarketplaceFacilitator,50.00,5.00\n"
            "ORD-001,2026-03-01+00:00,WA,State,MarketplaceFacilitator,50.00,5.00\n"
        )
        csv_file = tmp_path / "dup_state.csv"
        csv_file.write_text(csv_content)
        df = load_manual_csv(csv_file)
        wa = df[df["ship_to_state"] == "WA"]
        assert len(wa) == 1
        # Two State rows sum to $100 gross / $10 tax (groupby correctly sums both)
        assert abs(wa.iloc[0]["gross_sales"] - 100.0) < 0.01
        assert abs(wa.iloc[0]["tax_collected_marketplace"] - 10.0) < 0.01


    def test_promo_amount_subtracted_from_gross_sales(self, tmp_path: Path) -> None:
        """Promo_Amount_Basis (negative) reduces gross_sales."""
        csv_content = (
            "Order_ID,Order_Date,Ship_To_State,Jurisdiction_Level,"
            "Tax_Collection_Model,TaxExclusive_Selling_Price,"
            "Total_Tax_Collected_By_Amazon,Promo_Amount_Basis\n"
            "ORD-001,2026-03-01+00:00,NC,State,MarketplaceFacilitator,100.00,7.25,-20.00\n"
        )
        csv_file = tmp_path / "promo.csv"
        csv_file.write_text(csv_content)
        df = load_manual_csv(csv_file)
        nc = df[df["ship_to_state"] == "NC"]
        assert len(nc) == 1
        # gross_sales = 100.00 + (-20.00) = 80.00
        assert abs(nc.iloc[0]["gross_sales"] - 80.0) < 0.01

    def test_missing_promo_column_treated_as_zero(self, tmp_path: Path) -> None:
        """CSV without Promo_Amount_Basis column should not affect gross_sales."""
        csv_content = (
            "Order_ID,Order_Date,Ship_To_State,Jurisdiction_Level,"
            "Tax_Collection_Model,TaxExclusive_Selling_Price,"
            "Total_Tax_Collected_By_Amazon\n"
            "ORD-001,2026-03-01+00:00,WA,State,MarketplaceFacilitator,50.00,5.00\n"
        )
        csv_file = tmp_path / "no_promo_col.csv"
        csv_file.write_text(csv_content)
        df = load_manual_csv(csv_file)
        assert abs(df.iloc[0]["gross_sales"] - 50.0) < 0.01


class TestLoadSpApiTsvEdgeCases:
    def test_missing_shipping_price_defaults_to_zero(self, tmp_path: Path) -> None:
        """TSV missing shipping-price column should default to zero in gross_sales."""
        tsv_content = (
            "order-id\torder-date\tship-to-state\titem-price\t"
            "marketplace-facilitator-tax\ttax-collection-model\n"
            "ORD-001\t2026-03-01\tWA\t75.00\t7.50\tMarketplaceFacilitator\n"
        )
        tsv_file = tmp_path / "no_shipping.tsv"
        tsv_file.write_text(tsv_content)
        df = load_sp_api_tsv(tsv_file)
        assert len(df) == 1
        # gross_sales = item-price only (no shipping column)
        assert abs(df.iloc[0]["gross_sales"] - 75.0) < 0.01


class TestSpApiRequiredMoneyColumns:
    """A missing money column must fail loudly, not silently zero the filing."""

    def test_missing_item_price_raises(self, tmp_path: Path) -> None:
        tsv = (
            "order-id\torder-date\tship-to-state\t"
            "marketplace-facilitator-tax\ttax-collection-model\n"
            "ORD-1\t2026-03-01\tWA\t7.50\tMarketplaceFacilitator\n"
        )
        f = tmp_path / "no_item_price.tsv"
        f.write_text(tsv)
        with pytest.raises(ValueError, match="item-price"):
            load_sp_api_tsv(f)

    def test_missing_marketplace_facilitator_tax_raises(self, tmp_path: Path) -> None:
        tsv = (
            "order-id\torder-date\tship-to-state\t"
            "item-price\ttax-collection-model\n"
            "ORD-1\t2026-03-01\tWA\t75.00\tMarketplaceFacilitator\n"
        )
        f = tmp_path / "no_mf_tax.tsv"
        f.write_text(tsv)
        with pytest.raises(ValueError, match="marketplace-facilitator-tax"):
            load_sp_api_tsv(f)


class TestLoadAndNormalize:
    def test_auto_detects_csv(self, sample_csv_path: Path) -> None:
        df = load_and_normalize(sample_csv_path)
        assert list(df.columns) == NORMALIZED_COLUMNS
        assert len(df) == 3  # WA, CA, NC

    def test_auto_detects_tsv(self, sample_tsv_path: Path) -> None:
        df = load_and_normalize(sample_tsv_path)
        assert list(df.columns) == NORMALIZED_COLUMNS
        assert len(df) == 20


class TestStateNormalizationOnIngest:
    """Regression: messy Ship_To_State values must be canonicalized at load time
    so they are not silently dropped by the report's exact-match state filter."""

    _HEADER = (
        "Order_ID,Order_Date,Ship_To_State,Jurisdiction_Level,"
        "Tax_Collection_Model,TaxExclusive_Selling_Price,Total_Tax_Collected_By_Amazon\n"
    )

    def _write(self, tmp_path: Path, rows: str) -> Path:
        f = tmp_path / "messy.csv"
        f.write_text(self._HEADER + rows)
        return f

    def test_full_names_and_casing_collapse_to_one_code(self, tmp_path: Path) -> None:
        rows = (
            "ORD-1,2026-03-01+00:00,Ohio,State,MarketplaceFacilitator,100.00,7.00\n"
            "ORD-2,2026-03-01+00:00,OH,State,MarketplaceFacilitator,50.00,3.00\n"
            "ORD-3,2026-03-01+00:00,ohio,State,MarketplaceFacilitator,25.00,2.00\n"
        )
        df = load_manual_csv(self._write(tmp_path, rows))
        oh = df[df["ship_to_state"] == "OH"]
        assert len(oh) == 3  # all three orders survive under the canonical code
        assert abs(oh["gross_sales"].sum() - 175.00) < 0.01
        assert abs(oh["tax_collected_marketplace"].sum() - 12.00) < 0.01
        # No stray non-canonical state labels leaked into the normalized output.
        assert set(df["ship_to_state"]) == {"OH"}

    def test_sp_api_state_normalized(self, tmp_path: Path) -> None:
        tsv = (
            "order-id\torder-date\tship-to-state\titem-price\t"
            "marketplace-facilitator-tax\ttax-collection-model\n"
            "ORD-1\t2026-03-01\tWashington\t75.00\t7.50\tMarketplaceFacilitator\n"
        )
        f = tmp_path / "sp.tsv"
        f.write_text(tsv)
        df = load_sp_api_tsv(f)
        assert df.iloc[0]["ship_to_state"] == "WA"


class TestJurisdictionLevelRobustness:
    """The State-level filter must tolerate casing/whitespace and fail loudly
    (not silently emit an empty report) if it matches nothing."""

    _HEADER = (
        "Order_ID,Order_Date,Ship_To_State,Jurisdiction_Level,"
        "Tax_Collection_Model,TaxExclusive_Selling_Price,Total_Tax_Collected_By_Amazon\n"
    )

    def test_case_and_whitespace_variants_kept(self, tmp_path: Path) -> None:
        rows = (
            "ORD-1,2026-03-01+00:00,WA,STATE,MarketplaceFacilitator,50.00,5.00\n"
            "ORD-2,2026-03-01+00:00,NC, state ,MarketplaceFacilitator,30.00,2.00\n"
        )
        f = tmp_path / "jl.csv"
        f.write_text(self._HEADER + rows)
        df = load_manual_csv(f)
        assert set(df["ship_to_state"]) == {"WA", "NC"}

    def test_no_state_rows_raises(self, tmp_path: Path) -> None:
        rows = (
            "ORD-1,2026-03-01+00:00,WA,County,MarketplaceFacilitator,50.00,5.00\n"
            "ORD-2,2026-03-01+00:00,NC,City,MarketplaceFacilitator,30.00,2.00\n"
        )
        f = tmp_path / "no_state.csv"
        f.write_text(self._HEADER + rows)
        with pytest.raises(ValueError, match="[Ss]tate-level"):
            load_manual_csv(f)


class TestBlankKeyRowsNotDropped:
    """Regression: groupby(dropna=True) silently deleted orders with a blank
    Tax_Collection_Model (seller-collected) or blank Ship_To_State."""

    def test_blank_tax_collection_model_row_survives(self, tmp_path: Path) -> None:
        csv_content = (
            "Order_ID,Order_Date,Ship_To_State,Jurisdiction_Level,"
            "Tax_Collection_Model,TaxExclusive_Selling_Price,Total_Tax_Collected_By_Amazon\n"
            "ORD-1,2026-03-01+00:00,NC,State,,100.00,7.25\n"  # blank model = seller-collected
        )
        f = tmp_path / "blank_model.csv"
        f.write_text(csv_content)
        df = load_manual_csv(f)
        nc = df[df["ship_to_state"] == "NC"]
        assert len(nc) == 1  # was 0 — the whole order used to vanish
        assert abs(nc.iloc[0]["gross_sales"] - 100.00) < 0.01


class TestCoerceNumeric:
    def test_clean_data_returns_zero_issues(self) -> None:
        df = pd.DataFrame({"amount": [10.0, 20.0, 30.0]})
        n = coerce_numeric(df, "amount")
        assert n == 0
        assert df["amount"].tolist() == [10.0, 20.0, 30.0]

    def test_blank_values_are_legitimate_zeros(self) -> None:
        df = pd.DataFrame({"amount": [10.0, "", None]})
        n = coerce_numeric(df, "amount")
        assert n == 0  # blanks are not warnings
        assert df["amount"].tolist() == [10.0, 0.0, 0.0]

    def test_genuine_garbage_warns_and_counts(self, caplog) -> None:
        df = pd.DataFrame({"amount": ["10.00", "N/A", "oops"]})
        with caplog.at_level("WARNING"):
            n = coerce_numeric(df, "amount", context="test")
        assert n == 2  # N/A and oops are unparseable
        assert df["amount"].tolist() == [10.0, 0.0, 0.0]
        assert "could not be parsed" in caplog.text


class TestCoerceNumericFormats:
    """Common spreadsheet money formats must PARSE, not silently become 0.00."""

    def test_thousands_separator(self) -> None:
        df = pd.DataFrame({"amount": ["1,234.56"]})
        n = coerce_numeric(df, "amount")
        assert n == 0
        assert abs(df["amount"].iloc[0] - 1234.56) < 0.001

    def test_currency_symbol(self) -> None:
        df = pd.DataFrame({"amount": ["$5.00"]})
        n = coerce_numeric(df, "amount")
        assert n == 0
        assert abs(df["amount"].iloc[0] - 5.0) < 0.001

    def test_accounting_negative(self) -> None:
        df = pd.DataFrame({"amount": ["(20.00)"]})
        n = coerce_numeric(df, "amount")
        assert n == 0
        assert abs(df["amount"].iloc[0] - (-20.0)) < 0.001

    def test_combined_currency_thousands_negative(self) -> None:
        df = pd.DataFrame({"amount": ["($1,234.56)"]})
        n = coerce_numeric(df, "amount")
        assert n == 0
        assert abs(df["amount"].iloc[0] - (-1234.56)) < 0.001

    def test_custom_fill_value(self) -> None:
        df = pd.DataFrame({"amount": ["N/A"]})
        coerce_numeric(df, "amount", fill=-1.0)
        assert df["amount"].iloc[0] == -1.0
