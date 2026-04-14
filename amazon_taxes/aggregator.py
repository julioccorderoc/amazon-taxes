"""Aggregate normalized Amazon tax data by state for filing reports."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from amazon_taxes.loaders import coerce_numeric
from amazon_taxes.models import parse_period
from amazon_taxes.schema import Col, TaxModel, REPORT_COLUMNS


def load_report(csv_path: Path) -> pd.DataFrame:
    """Read a normalized report CSV from the data cache."""
    df = pd.read_csv(csv_path)
    df[Col.ORDER_DATE] = pd.to_datetime(df[Col.ORDER_DATE])
    for c in (Col.GROSS_SALES, Col.TAX_COLLECTED_MF):
        coerce_numeric(df, c, context="cache_load")
    return df


def filter_states(df: pd.DataFrame, states: list[str]) -> pd.DataFrame:
    """Keep only rows matching the given state codes."""
    codes = [s.upper() for s in states]
    return df[df[Col.SHIP_TO_STATE].isin(codes)].copy()


def filter_period(df: pd.DataFrame, period_str: str) -> pd.DataFrame:
    """Filter rows where order_date falls within the period range."""
    start, end = parse_period(period_str)
    start_ts = pd.Timestamp(start)
    end_ts = pd.Timestamp(end) + pd.Timedelta(days=1) - pd.Timedelta(nanoseconds=1)
    mask = (df[Col.ORDER_DATE] >= start_ts) & (df[Col.ORDER_DATE] <= end_ts)
    return df[mask].copy()


def aggregate_by_state(df: pd.DataFrame) -> pd.DataFrame:
    """Group by state and compute filing totals."""
    if df.empty:
        return pd.DataFrame(columns=REPORT_COLUMNS)

    # Split into marketplace-facilitated vs seller-collected sales
    is_facilitator = df[Col.TAX_COLLECTION_MODEL] == TaxModel.MARKETPLACE_FACILITATOR

    grouped = df.groupby(Col.SHIP_TO_STATE, as_index=False).agg(
        gross_sales=(Col.GROSS_SALES, "sum"),
        tax_collected_marketplace=(Col.TAX_COLLECTED_MF, "sum"),
    )

    # Marketplace facilitator sales = those where Amazon collected tax on your behalf
    mf = df[is_facilitator].groupby(Col.SHIP_TO_STATE, as_index=False).agg(
        mf_sales=(Col.GROSS_SALES, "sum"),
    )
    grouped = grouped.merge(mf, on=Col.SHIP_TO_STATE, how="left")
    grouped[Col.MF_SALES] = grouped[Col.MF_SALES].fillna(0.0)

    # Taxable = gross minus marketplace facilitator sales (sales YOU owe tax on)
    grouped[Col.TAXABLE_SALES] = grouped[Col.GROSS_SALES] - grouped[Col.MF_SALES]

    # Tax owed = taxable sales that weren't covered by marketplace collection
    # (For marketplace-only sellers this will be $0.00, but now it's computed, not assumed)
    seller_collected = df[~is_facilitator].groupby(Col.SHIP_TO_STATE, as_index=False).agg(
        seller_tax=(Col.TAX_COLLECTED_MF, "sum"),
    )
    grouped = grouped.merge(seller_collected, on=Col.SHIP_TO_STATE, how="left")
    grouped[Col.TAX_OWED] = grouped["seller_tax"].fillna(0.0)
    grouped = grouped.rename(columns={Col.SHIP_TO_STATE: Col.STATE})

    return grouped[REPORT_COLUMNS]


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
    result[Col.PERIOD] = period_str
    return result
