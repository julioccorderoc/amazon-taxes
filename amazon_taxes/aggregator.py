"""Aggregate normalized Amazon tax data by state for filing reports."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from amazon_taxes.loaders import coerce_numeric
from amazon_taxes.models import parse_period
from amazon_taxes.schema import Col, TaxModel, REPORT_COLUMNS
from amazon_taxes.states import VALID_CODES, normalize_state_series


@dataclass(frozen=True)
class Reconciliation:
    """Row-count accounting for a report run: every input row lands in exactly
    one bucket, so silent drops become visible.

    Invariant: ``rows_in == categorized + excluded_out_of_period
                            + excluded_unrequested_state``.
    """

    rows_in: int
    categorized: int
    excluded_out_of_period: int
    excluded_unrequested_state: int
    zero_match_states: list[str] = field(default_factory=list)
    unrecognized_states: dict[str, int] = field(default_factory=dict)
    # Dollars fed into aggregation vs. dollars reported out. Unlike the row
    # buckets (which partition by construction), this compares against the
    # aggregation OUTPUT, so it actually catches row loss inside the merges.
    categorized_gross: float = 0.0
    reported_gross: float = 0.0

    @property
    def rows_balanced(self) -> bool:
        return self.rows_in == (
            self.categorized
            + self.excluded_out_of_period
            + self.excluded_unrequested_state
        )

    @property
    def dollars_balanced(self) -> bool:
        return abs(self.categorized_gross - self.reported_gross) < 0.005

    @property
    def balanced(self) -> bool:
        return self.rows_balanced and self.dollars_balanced

    def summary(self) -> str:
        """Human-readable reconciliation block for the CLI (stderr)."""
        row_check = "OK" if self.rows_balanced else "MISMATCH"
        dollar_check = "OK" if self.dollars_balanced else "MISMATCH"
        lines = [
            f"Rows read:                    {self.rows_in}",
            f"Categorized to states:        {self.categorized}",
            f"Excluded (out of period):     {self.excluded_out_of_period}",
            f"Excluded (unrequested state): {self.excluded_unrequested_state}",
            f"Row reconciliation: {self.categorized} + {self.excluded_out_of_period} "
            f"+ {self.excluded_unrequested_state} == {self.rows_in} [{row_check}]",
            f"Dollar reconciliation: categorized ${self.categorized_gross:,.2f} "
            f"== reported ${self.reported_gross:,.2f} [{dollar_check}]",
        ]
        if not self.balanced:
            lines.append(
                "ERROR: reconciliation MISMATCH — rows or dollars were lost "
                "between input and report. Do not file these numbers."
            )
        if self.zero_match_states:
            lines.append(
                "WARNING: requested state(s) with ZERO matching rows "
                f"(no sales, or data dropped?): {', '.join(self.zero_match_states)}"
            )
        if self.unrecognized_states:
            summ = ", ".join(
                f"{v!r}×{n}" for v, n in sorted(self.unrecognized_states.items())
            )
            lines.append(
                f"WARNING: in-period rows with unrecognized (non-US) state values: {summ}"
            )
        return "\n".join(lines)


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


def _dedupe_preserving_order(values: list[str]) -> list[str]:
    seen: list[str] = []
    for v in values:
        if v not in seen:
            seen.append(v)
    return seen


def _reindex_to_requested(agg: pd.DataFrame, codes: list[str]) -> pd.DataFrame:
    """Ensure every requested state has a row (explicit $0.00 when absent),
    ordered to match the requested list."""
    indexed = agg.set_index(Col.STATE)
    numeric_cols = list(indexed.columns)
    rows = []
    for code in codes:
        if code in indexed.index:
            rows.append(indexed.loc[code])
        else:
            rows.append(pd.Series({c: 0.0 for c in numeric_cols}, name=code))
    out = pd.DataFrame(rows)
    out.index.name = Col.STATE
    return out.reset_index()[REPORT_COLUMNS]


def build_report(
    data_path: Path,
    period_str: str,
    states: list[str],
) -> tuple[pd.DataFrame, Reconciliation]:
    """Load normalized data, filter, aggregate, and return (report, reconciliation).

    The report always contains one row per requested state (explicit $0.00 when
    a state had no matching rows). The reconciliation accounts for every input
    row so silent drops surface instead of vanishing.
    """
    codes = _dedupe_preserving_order([s.strip().upper() for s in states])

    df = load_report(data_path)

    # Defense-in-depth: canonicalize states on the report path too, so a stale
    # cache written before ingest-time normalization still reports correctly.
    df = df.copy()
    df[Col.SHIP_TO_STATE], _ = normalize_state_series(df[Col.SHIP_TO_STATE])
    rows_in = len(df)

    in_period = filter_period(df, period_str)
    excluded_out_of_period = rows_in - len(in_period)

    matched = filter_states(in_period, codes)
    categorized = len(matched)
    excluded_unrequested_state = len(in_period) - categorized

    present = set(matched[Col.SHIP_TO_STATE].unique()) if not matched.empty else set()
    zero_match_states = [c for c in codes if c not in present]

    unrecognized: dict[str, int] = {}
    if not in_period.empty:
        bad = in_period[
            ~in_period[Col.SHIP_TO_STATE].isin(VALID_CODES)
            & (in_period[Col.SHIP_TO_STATE].astype(str).str.strip() != "")
        ]
        unrecognized = {
            str(k): int(v)
            for k, v in bad[Col.SHIP_TO_STATE].value_counts().items()
        }

    result = _reindex_to_requested(aggregate_by_state(matched), codes)

    categorized_gross = float(matched[Col.GROSS_SALES].sum()) if not matched.empty else 0.0
    reported_gross = float(result[Col.GROSS_SALES].sum())

    result[Col.PERIOD] = period_str

    recon = Reconciliation(
        rows_in=rows_in,
        categorized=categorized,
        excluded_out_of_period=excluded_out_of_period,
        excluded_unrequested_state=excluded_unrequested_state,
        zero_match_states=zero_match_states,
        unrecognized_states=unrecognized,
        categorized_gross=categorized_gross,
        reported_gross=reported_gross,
    )
    return result, recon
