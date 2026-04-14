"""Normalize Amazon tax reports into a common internal schema.

Supports two input formats:
- Manual CSV: Seller Central "Combined Sales Tax Report" (60 columns, multi-row per order)
- SP-API TSV: GET_FLAT_FILE_SALES_TAX_DATA (48 columns, one row per order line)

Both are normalized to:
    order_id, order_date, ship_to_state, gross_sales, tax_collected_marketplace, tax_collection_model
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

NORMALIZED_COLUMNS = [
    "order_id",
    "order_date",
    "ship_to_state",
    "gross_sales",
    "tax_collected_marketplace",
    "tax_collection_model",
]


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
    df = pd.read_csv(csv_path)

    # Drop fully empty rows (trailing blank lines)
    df = df.dropna(subset=["Order_ID"])
    df = df[df["Order_ID"].astype(str).str.strip() != ""]

    # Keep only State-level jurisdiction rows (sub-state rows lack tax totals)
    df = df[df["Jurisdiction_Level"] == "State"].copy()

    # Coerce numeric columns
    for col in ("TaxExclusive_Selling_Price", "Total_Tax_Collected_By_Amazon"):
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)

    # Group by order + state: sum selling price across OUR_PRICE + SHIPPING,
    # sum tax collected (appears on State-level rows)
    grouped = df.groupby(
        ["Order_ID", "Order_Date", "Ship_To_State", "Tax_Collection_Model"],
        as_index=False,
    ).agg(
        gross_sales=("TaxExclusive_Selling_Price", "sum"),
        tax_collected_marketplace=("Total_Tax_Collected_By_Amazon", "sum"),
    )

    grouped = grouped.rename(columns={
        "Order_ID": "order_id",
        "Order_Date": "order_date",
        "Ship_To_State": "ship_to_state",
        "Tax_Collection_Model": "tax_collection_model",
    })

    grouped["order_date"] = pd.to_datetime(
        grouped["order_date"].str.replace(r"[+-]\d{2}:\d{2}$", "", regex=True)
    )

    return grouped[NORMALIZED_COLUMNS]


def load_sp_api_tsv(tsv_path: Path) -> pd.DataFrame:
    """Normalize an SP-API GET_FLAT_FILE_SALES_TAX_DATA TSV."""
    df = pd.read_csv(tsv_path, sep="\t")

    df["order-date"] = pd.to_datetime(df["order-date"]).dt.normalize()

    for col in ("item-price", "shipping-price", "marketplace-facilitator-tax"):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)

    item_price = df.get("item-price", pd.Series(0.0, index=df.index))
    shipping_price = df.get("shipping-price", pd.Series(0.0, index=df.index))
    mf_tax = df.get("marketplace-facilitator-tax", pd.Series(0.0, index=df.index))

    result = pd.DataFrame({
        "order_id": df["order-id"],
        "order_date": df["order-date"],
        "ship_to_state": df["ship-to-state"],
        "gross_sales": item_price + shipping_price,
        "tax_collected_marketplace": mf_tax,
        "tax_collection_model": df.get(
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
