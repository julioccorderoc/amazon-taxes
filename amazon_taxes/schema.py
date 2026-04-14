"""Single source of truth for column names, magic strings, and column orderings.

Every module that touches DataFrame column names imports from here instead of
hardcoding strings. Pure constants -- no I/O, no pandas dependency.
"""

from __future__ import annotations

from enum import StrEnum


class Col(StrEnum):
    """Normalized DataFrame column names used across the pipeline."""

    ORDER_ID = "order_id"
    ORDER_DATE = "order_date"
    SHIP_TO_STATE = "ship_to_state"
    GROSS_SALES = "gross_sales"
    TAX_COLLECTED_MF = "tax_collected_marketplace"
    TAX_COLLECTION_MODEL = "tax_collection_model"

    # Aggregated-report columns (produced by aggregator, consumed by output)
    STATE = "state"
    MF_SALES = "mf_sales"
    TAXABLE_SALES = "taxable_sales"
    TAX_OWED = "tax_owed"
    PERIOD = "period"


class TaxModel(StrEnum):
    """Known values for the tax_collection_model field."""

    MARKETPLACE_FACILITATOR = "MarketplaceFacilitator"


# Ordered column lists derived from the enum -- never hand-maintained.
NORMALIZED_COLUMNS: list[str] = [
    Col.ORDER_ID,
    Col.ORDER_DATE,
    Col.SHIP_TO_STATE,
    Col.GROSS_SALES,
    Col.TAX_COLLECTED_MF,
    Col.TAX_COLLECTION_MODEL,
]

REPORT_COLUMNS: list[str] = [
    Col.STATE,
    Col.GROSS_SALES,
    Col.MF_SALES,
    Col.TAXABLE_SALES,
    Col.TAX_COLLECTED_MF,
    Col.TAX_OWED,
]

CSV_COLUMNS: list[str] = [
    Col.STATE,
    Col.PERIOD,
    Col.GROSS_SALES,
    Col.MF_SALES,
    Col.TAXABLE_SALES,
    Col.TAX_COLLECTED_MF,
    Col.TAX_OWED,
]
