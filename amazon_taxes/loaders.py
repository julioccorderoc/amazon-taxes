"""Normalize Amazon tax reports into a common internal schema.

Supports two input formats:
- Manual CSV: Seller Central "Combined Sales Tax Report" (60 columns, multi-row per order)
- SP-API TSV: GET_FLAT_FILE_SALES_TAX_DATA (48 columns, one row per order line)

Both are normalized to:
    order_id, order_date, ship_to_state, gross_sales, tax_collected_marketplace, tax_collection_model
"""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

from amazon_taxes.schema import Col, NORMALIZED_COLUMNS
from amazon_taxes.states import normalize_state_series

logger = logging.getLogger(__name__)


def _warn_unmatched_states(unmatched: dict[str, int], context: str) -> None:
    """Surface state values that aren't recognized US codes (never drop silently)."""
    if unmatched:
        summary = ", ".join(f"{v!r}×{n}" for v, n in sorted(unmatched.items()))
        logger.warning(
            "[%s] %d row(s) have a Ship_To_State that is not a recognized US "
            "state/territory and will not match any --states filter: %s",
            context, sum(unmatched.values()), summary,
        )


def _clean_numeric_strings(series: pd.Series) -> pd.Series:
    """Strip common US spreadsheet money formatting so real values parse.

    Handles currency symbols, thousands separators, and accounting-style
    negatives — e.g. '$1,234.56' -> '1234.56', '(20.00)' -> '-20.00'. Only
    touches string/object columns; already-numeric columns pass through. Values
    that are still non-numeric afterward remain unparseable and get flagged by
    coerce_numeric (they are not silently accepted).
    """
    if not (series.dtype == object or pd.api.types.is_string_dtype(series)):
        return series

    text = series.astype("string").str.strip()
    # Accounting negatives: (123.45) -> -123.45
    text = text.str.replace(r"^\((.*)\)$", r"-\1", regex=True)
    # Drop currency symbols, thousands separators, and internal spaces.
    text = text.str.replace(r"[$,\s]", "", regex=True)
    # Preserve original missingness (astype("string") keeps <NA>).
    return text


def coerce_numeric(
    df: pd.DataFrame,
    column: str,
    *,
    fill: float = 0.0,
    context: str = "",
) -> int:
    """Coerce a column to numeric, fill NaN, return count of coerced values.

    Logs a warning for each non-empty value that couldn't be parsed.
    Empty/blank values are treated as legitimate zeros (common in Amazon CSVs).
    """
    original = df[column].copy()
    df[column] = pd.to_numeric(_clean_numeric_strings(df[column]), errors="coerce")

    # Find values that became NaN but weren't originally empty/NaN
    was_present = original.notna() & (original.astype(str).str.strip() != "")
    became_nan = df[column].isna()
    coerced_mask = was_present & became_nan

    n_coerced = int(coerced_mask.sum())
    if n_coerced > 0:
        bad_rows = df.index[coerced_mask].tolist()[:5]
        bad_vals = original[coerced_mask].head(5).tolist()
        label = f"[{context}] " if context else ""
        logger.warning(
            "%s%d value(s) in '%s' could not be parsed as numeric "
            "(rows %s, values: %s). Filled with %.2f.",
            label, n_coerced, column, bad_rows, bad_vals, fill,
        )

    df[column] = df[column].fillna(fill)
    return n_coerced


def detect_format(path: Path) -> str:
    """Sniff file headers to determine format: 'manual_csv' or 'sp_api_tsv'."""
    with open(path, encoding="utf-8") as f:
        header = f.readline()

    if "Order_ID" in header and "Jurisdiction_Level" in header:
        return "manual_csv"
    if "order-id" in header and "ship-to-state" in header:
        return "sp_api_tsv"

    raise ValueError(
        f"Unrecognized report format in {path.name}. "
        "Expected Seller Central CSV or SP-API TSV headers."
    )


def load_manual_csv(csv_path: Path) -> pd.DataFrame:
    """Normalize a Seller Central Combined Sales Tax Report CSV."""
    df = pd.read_csv(csv_path, low_memory=False)

    # Drop fully empty rows (trailing blank lines)
    df = df.dropna(subset=["Order_ID"])
    df = df[df["Order_ID"].astype(str).str.strip() != ""]

    # Keep only State-level jurisdiction rows (sub-state rows lack tax totals).
    # Match case/whitespace-insensitively so a label change doesn't silently
    # drop everything.
    jurisdiction = df["Jurisdiction_Level"].astype("string").str.strip().str.casefold()
    df = df[jurisdiction == "state"].copy()
    if df.empty:
        raise ValueError(
            "No State-level rows found (Jurisdiction_Level). The report format "
            "may have changed — refusing to emit an empty report instead of "
            "silently reporting $0."
        )

    # Canonicalize state values BEFORE grouping/filtering so messy labels
    # ("Ohio", "oh", "North Carolina") aren't silently dropped downstream.
    df["Ship_To_State"], unmatched = normalize_state_series(df["Ship_To_State"])
    _warn_unmatched_states(unmatched, "manual_csv")

    # A blank Tax_Collection_Model is a real value (seller-collected orders).
    # Fill it so the groupby key isn't NaN — otherwise the row is dropped.
    df["Tax_Collection_Model"] = df["Tax_Collection_Model"].fillna("")

    # Coerce numeric columns (warns on unparseable non-empty values)
    for col in ("TaxExclusive_Selling_Price", "Total_Tax_Collected_By_Amazon"):
        coerce_numeric(df, col, context="manual_csv")

    # Subtract promotions: Promo_Amount_Basis contains negative values (or NaN)
    if "Promo_Amount_Basis" in df.columns:
        coerce_numeric(df, "Promo_Amount_Basis", context="manual_csv")
    else:
        df["Promo_Amount_Basis"] = 0.0
    df["_net_selling"] = df["TaxExclusive_Selling_Price"] + df["Promo_Amount_Basis"]

    # Group by order + state: sum net selling price across OUR_PRICE + SHIPPING,
    # sum tax collected (appears on State-level rows)
    grouped = df.groupby(
        ["Order_ID", "Order_Date", "Ship_To_State", "Tax_Collection_Model"],
        as_index=False,
        dropna=False,  # never silently drop a row for a blank group key
    ).agg(
        gross_sales=("_net_selling", "sum"),
        tax_collected_marketplace=("Total_Tax_Collected_By_Amazon", "sum"),
    )

    grouped = grouped.rename(columns={
        "Order_ID": Col.ORDER_ID,
        "Order_Date": Col.ORDER_DATE,
        "Ship_To_State": Col.SHIP_TO_STATE,
        "Tax_Collection_Model": Col.TAX_COLLECTION_MODEL,
    })

    grouped["order_date"] = pd.to_datetime(
        grouped["order_date"].str.replace(r"[+-]\d{2}:\d{2}$", "", regex=True)
    )

    return grouped[NORMALIZED_COLUMNS]


def load_sp_api_tsv(tsv_path: Path) -> pd.DataFrame:
    """Normalize an SP-API GET_FLAT_FILE_SALES_TAX_DATA TSV."""
    df = pd.read_csv(tsv_path, sep="\t")

    # Fail loud on a missing money column rather than silently reporting $0.
    # (shipping-price is genuinely optional and defaults to 0.)
    required = ("item-price", "marketplace-facilitator-tax")
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(
            f"SP-API report {tsv_path.name} is missing required column(s): "
            f"{', '.join(missing)}. Refusing to report — totals would be wrong."
        )

    df["order-date"] = pd.to_datetime(df["order-date"]).dt.normalize()

    for col in ("item-price", "shipping-price", "marketplace-facilitator-tax"):
        if col in df.columns:
            coerce_numeric(df, col, context="sp_api_tsv")

    item_price = df.get("item-price", pd.Series(0.0, index=df.index))
    shipping_price = df.get("shipping-price", pd.Series(0.0, index=df.index))
    mf_tax = df.get("marketplace-facilitator-tax", pd.Series(0.0, index=df.index))

    ship_to_state, unmatched = normalize_state_series(df["ship-to-state"])
    _warn_unmatched_states(unmatched, "sp_api_tsv")

    result = pd.DataFrame({
        Col.ORDER_ID: df["order-id"],
        Col.ORDER_DATE: df["order-date"],
        Col.SHIP_TO_STATE: ship_to_state,
        Col.GROSS_SALES: item_price + shipping_price,
        Col.TAX_COLLECTED_MF: mf_tax,
        Col.TAX_COLLECTION_MODEL: df.get(
            "tax-collection-model",
            pd.Series("", index=df.index),
        ),
    })

    return result[NORMALIZED_COLUMNS]


def load_and_normalize(path: Path) -> pd.DataFrame:
    """Auto-detect format and return a normalized DataFrame."""
    fmt = detect_format(path)
    if fmt == "manual_csv":
        return load_manual_csv(path)
    return load_sp_api_tsv(path)
