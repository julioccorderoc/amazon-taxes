"""Aggregate normalized Amazon tax data by state for filing reports."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from amazon_taxes.models import parse_period


def load_report(csv_path: Path) -> pd.DataFrame:
    """Read a normalized report CSV from the data cache."""
    df = pd.read_csv(csv_path)
    df["order_date"] = pd.to_datetime(df["order_date"])
    for col in ("gross_sales", "tax_collected_marketplace"):
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
    return df


def filter_states(df: pd.DataFrame, states: list[str]) -> pd.DataFrame:
    """Keep only rows matching the given state codes."""
    codes = [s.upper() for s in states]
    return df[df["ship_to_state"].isin(codes)].copy()


def filter_period(df: pd.DataFrame, period_str: str) -> pd.DataFrame:
    """Filter rows where order_date falls within the period range."""
    start, end = parse_period(period_str)
    start_ts = pd.Timestamp(start)
    end_ts = pd.Timestamp(end) + pd.Timedelta(days=1) - pd.Timedelta(nanoseconds=1)
    mask = (df["order_date"] >= start_ts) & (df["order_date"] <= end_ts)
    return df[mask].copy()


def aggregate_by_state(df: pd.DataFrame) -> pd.DataFrame:
    """Group by state and compute filing totals."""
    if df.empty:
        return pd.DataFrame(columns=[
            "state", "gross_sales", "mf_sales",
            "taxable_sales", "tax_collected_marketplace", "tax_owed",
        ])

    # Split into marketplace-facilitated vs seller-collected sales
    is_facilitator = df["tax_collection_model"] == "MarketplaceFacilitator"

    grouped = df.groupby("ship_to_state", as_index=False).agg(
        gross_sales=("gross_sales", "sum"),
        tax_collected_marketplace=("tax_collected_marketplace", "sum"),
    )

    # Marketplace facilitator sales = those where Amazon collected tax on your behalf
    mf = df[is_facilitator].groupby("ship_to_state", as_index=False).agg(
        mf_sales=("gross_sales", "sum"),
    )
    grouped = grouped.merge(mf, on="ship_to_state", how="left")
    grouped["mf_sales"] = grouped["mf_sales"].fillna(0.0)

    # Taxable = gross minus marketplace facilitator sales (sales YOU owe tax on)
    grouped["taxable_sales"] = grouped["gross_sales"] - grouped["mf_sales"]

    # Tax owed = taxable sales that weren't covered by marketplace collection
    # (For marketplace-only sellers this will be $0.00, but now it's computed, not assumed)
    seller_collected = df[~is_facilitator].groupby("ship_to_state", as_index=False).agg(
        seller_tax=("tax_collected_marketplace", "sum"),
    )
    grouped = grouped.merge(seller_collected, on="ship_to_state", how="left")
    grouped["tax_owed"] = grouped["seller_tax"].fillna(0.0)
    grouped = grouped.rename(columns={"ship_to_state": "state"})

    return grouped[[
        "state",
        "gross_sales",
        "mf_sales",
        "taxable_sales",
        "tax_collected_marketplace",
        "tax_owed",
    ]]


def build_report(
    data_path: Path,
    period_str: str,
    states: list[str],
) -> pd.DataFrame:
    """Load normalized data, filter, aggregate, and return a filing report."""
    df = load_report(data_path)
    df = filter_period(df, period_str)
    df = filter_states(df, states)
    result = aggregate_by_state(df)
    result["period"] = period_str
    return result
