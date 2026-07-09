"""Tests for amazon_taxes.aggregator — filtering and groupby on normalized data."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from amazon_taxes.aggregator import (
    Reconciliation,
    aggregate_by_state,
    build_report,
    filter_period,
    filter_states,
)


@pytest.fixture
def normalized_cache(tmp_data_dir: Path, normalized_csv_df: pd.DataFrame) -> Path:
    """Write normalized CSV to a temp cache file for build_report tests."""
    cache_path = tmp_data_dir / "sales_tax_Q1-2026.csv"
    normalized_csv_df.to_csv(cache_path, index=False)
    return cache_path


class TestFilterStates:
    def test_filters_to_requested_states(self, normalized_csv_df: pd.DataFrame) -> None:
        result = filter_states(normalized_csv_df, ["WA"])
        assert len(result) == 1
        assert result.iloc[0]["ship_to_state"] == "WA"

    def test_case_insensitive(self, normalized_csv_df: pd.DataFrame) -> None:
        result = filter_states(normalized_csv_df, ["wa", "nc"])
        assert set(result["ship_to_state"]) == {"WA", "NC"}

    def test_missing_state_returns_empty(self, normalized_csv_df: pd.DataFrame) -> None:
        result = filter_states(normalized_csv_df, ["TX"])
        assert len(result) == 0


class TestFilterPeriod:
    def test_filters_march_2026(self, normalized_csv_df: pd.DataFrame) -> None:
        # WA=Feb 28, NC=Feb 27, CA=Mar 1 — only CA in March
        result = filter_period(normalized_csv_df, "2026-03")
        assert len(result) == 1
        assert result.iloc[0]["ship_to_state"] == "CA"

    def test_filters_q1_2026(self, normalized_csv_df: pd.DataFrame) -> None:
        # All 3 orders fall within Q1 (Jan-Mar)
        result = filter_period(normalized_csv_df, "Q1-2026")
        assert len(result) == 3

    def test_wrong_period_returns_empty(self, normalized_csv_df: pd.DataFrame) -> None:
        result = filter_period(normalized_csv_df, "Q2-2026")
        assert len(result) == 0

    def test_last_day_with_time_component_included(self) -> None:
        """Orders on the last day of a period with non-midnight time should be included."""
        df = pd.DataFrame({
            "order_id": ["TEST-001"],
            "order_date": pd.to_datetime(["2026-03-31 14:23:00"]),
            "ship_to_state": ["WA"],
            "gross_sales": [100.0],
            "tax_collected_marketplace": [10.0],
            "tax_collection_model": ["MarketplaceFacilitator"],
        })
        result = filter_period(df, "Q1-2026")
        assert len(result) == 1


class TestAggregateByState:
    def test_groups_by_state(self, normalized_csv_df: pd.DataFrame) -> None:
        result = aggregate_by_state(normalized_csv_df)
        assert len(result) == 3
        assert set(result["state"]) == {"WA", "NC", "CA"}

    def test_wa_totals(self, normalized_csv_df: pd.DataFrame) -> None:
        result = aggregate_by_state(normalized_csv_df)
        wa = result[result["state"] == "WA"]
        assert abs(wa.iloc[0]["gross_sales"] - 29.95) < 0.01
        assert abs(wa.iloc[0]["tax_collected_marketplace"] - 2.97) < 0.01

    def test_output_columns(self, normalized_csv_df: pd.DataFrame) -> None:
        result = aggregate_by_state(normalized_csv_df)
        expected = ["state", "gross_sales", "mf_sales", "taxable_sales",
                    "tax_collected_marketplace", "tax_owed"]
        assert list(result.columns) == expected

    def test_mixed_tax_collection_model(self) -> None:
        """Seller-collected orders produce non-zero tax_owed."""
        df = pd.DataFrame({
            "ship_to_state": ["WA", "WA"],
            "gross_sales": [100.0, 50.0],
            "tax_collected_marketplace": [10.0, 5.0],
            "tax_collection_model": ["MarketplaceFacilitator", "SellerCollected"],
        })
        result = aggregate_by_state(df)
        wa = result[result["state"] == "WA"].iloc[0]
        assert wa["gross_sales"] == 150.0
        assert wa["tax_owed"] == 5.0

    def test_empty_input(self) -> None:
        empty = pd.DataFrame(columns=[
            "order_id", "order_date", "ship_to_state",
            "gross_sales", "tax_collected_marketplace", "tax_collection_model",
        ])
        result = aggregate_by_state(empty)
        assert len(result) == 0


class TestBuildReport:
    def test_builds_from_cache(self, normalized_cache: Path) -> None:
        result, _ = build_report(normalized_cache, "Q1-2026", ["WA", "NC"])
        assert set(result["state"]) == {"WA", "NC"}
        assert "period" in result.columns
        assert (result["period"] == "Q1-2026").all()

    def test_single_state(self, normalized_cache: Path) -> None:
        result, _ = build_report(normalized_cache, "Q1-2026", ["WA"])
        assert len(result) == 1
        assert result.iloc[0]["state"] == "WA"

    def test_excludes_unrequested_states(self, normalized_cache: Path) -> None:
        result, _ = build_report(normalized_cache, "Q1-2026", ["WA", "NC"])
        assert "CA" not in result["state"].values


class TestRequestedStateZeroFill:
    """A requested state with no matching rows must appear as an explicit $0.00
    row AND be flagged — so 'no sales' is distinguishable from 'data dropped'."""

    def test_requested_state_with_no_rows_appears_as_zero(self, normalized_cache: Path) -> None:
        result, _ = build_report(normalized_cache, "Q1-2026", ["WA", "GA"])
        assert "GA" in result["state"].values
        ga = result[result["state"] == "GA"].iloc[0]
        assert ga["gross_sales"] == 0.0
        assert ga["tax_owed"] == 0.0

    def test_requested_states_ordering_preserved(self, normalized_cache: Path) -> None:
        result, _ = build_report(normalized_cache, "Q1-2026", ["NC", "GA", "WA"])
        assert list(result["state"]) == ["NC", "GA", "WA"]


class TestStaleCacheDefense:
    """Defense-in-depth: a cache written before ingest-time normalization
    (messy states baked in) must still aggregate correctly at report time."""

    def test_messy_states_in_cache_still_aggregate(self, tmp_data_dir: Path) -> None:
        cache = tmp_data_dir / "sales_tax_Q1-2026.csv"
        pd.DataFrame({
            "order_id": ["a", "b", "c"],
            "order_date": pd.to_datetime(["2026-02-01", "2026-02-02", "2026-02-03"]),
            "ship_to_state": ["Ohio", "OH", "oh"],
            "gross_sales": [100.0, 50.0, 25.0],
            "tax_collected_marketplace": [7.0, 3.5, 1.75],
            "tax_collection_model": ["MarketplaceFacilitator"] * 3,
        }).to_csv(cache, index=False)
        result, recon = build_report(cache, "Q1-2026", ["OH"])
        oh = result[result["state"] == "OH"].iloc[0]
        assert abs(oh["gross_sales"] - 175.0) < 0.01
        assert recon.categorized == 3


class TestReconciliation:
    """Every input row is accounted for: categorized + excluded_by_reason == rows_in."""

    def test_counts_partition_rows_in(self, normalized_cache: Path) -> None:
        # Cache holds WA(Feb28), NC(Feb27), CA(Mar1) — all within Q1.
        _, recon = build_report(normalized_cache, "Q1-2026", ["WA", "NC"])
        assert recon.rows_in == 3
        assert recon.excluded_out_of_period == 0
        assert recon.categorized == 2                # WA, NC
        assert recon.excluded_unrequested_state == 1  # CA present but not requested
        assert recon.balanced

    def test_out_of_period_rows_counted(self, normalized_cache: Path) -> None:
        # Only CA falls in March; WA and NC are out of period.
        _, recon = build_report(normalized_cache, "2026-03", ["CA"])
        assert recon.excluded_out_of_period == 2
        assert recon.categorized == 1
        assert recon.balanced

    def test_zero_match_state_reported(self, normalized_cache: Path) -> None:
        _, recon = build_report(normalized_cache, "Q1-2026", ["WA", "GA"])
        assert recon.zero_match_states == ["GA"]

    def test_summary_is_human_readable(self, normalized_cache: Path) -> None:
        _, recon = build_report(normalized_cache, "Q1-2026", ["WA", "NC"])
        text = recon.summary()
        assert "Rows read" in text
        assert "3" in text

    def test_dollars_reconcile_against_aggregation_output(self, normalized_cache: Path) -> None:
        # The dollars fed into aggregation must equal the dollars reported out,
        # or a row was lost/duplicated in aggregate_by_state.
        _, recon = build_report(normalized_cache, "Q1-2026", ["WA", "NC"])
        assert abs(recon.categorized_gross - recon.reported_gross) < 0.005
        assert recon.balanced

    def test_dollar_mismatch_is_detected(self) -> None:
        # A discrepancy between input and reported dollars must flip `balanced`
        # and surface as MISMATCH — this branch must be reachable, not dead code.
        recon = Reconciliation(
            rows_in=1,
            categorized=1,
            excluded_out_of_period=0,
            excluded_unrequested_state=0,
            categorized_gross=100.0,
            reported_gross=90.0,
        )
        assert not recon.balanced
        assert "MISMATCH" in recon.summary()
