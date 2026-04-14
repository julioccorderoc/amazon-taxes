# RFC-002: Extract a Schema Contract

## Problem

Column names are scattered as hardcoded strings across 3 modules with no shared contract:

- **`loaders.py`** line 17-23: `NORMALIZED_COLUMNS = ["order_id", "order_date", "ship_to_state", "gross_sales", "tax_collected_marketplace", "tax_collection_model"]`
- **`aggregator.py`**: hardcodes `"order_date"`, `"ship_to_state"`, `"tax_collection_model"`, `"gross_sales"`, `"tax_collected_marketplace"` as bare strings. Line 44 hardcodes the magic string `"MarketplaceFacilitator"`.
- **`output.py`**: hardcodes 6 columns for Rich table (lines 20-25) and 7 columns for CSV (lines 58-66), each with its own ordering.

A renamed column breaks the pipeline silently at runtime with a `KeyError` deep in aggregation or formatting. There are actually **two schemas** that are never formally defined:

1. **Normalized orders**: order_id, order_date, ship_to_state, gross_sales, tax_collected_marketplace, tax_collection_model (from loaders)
2. **Aggregated report**: state, gross_sales, mf_sales, taxable_sales, tax_collected_marketplace, tax_owed (from aggregator)

### Modules involved

- `amazon_taxes/loaders.py` (`NORMALIZED_COLUMNS`)
- `amazon_taxes/aggregator.py` (hardcoded column names + magic string)
- `amazon_taxes/output.py` (hardcoded column lists)

## Designs Explored

### Design A: StrEnum Constants Module

Single `schema.py` with `Col(StrEnum)` for all column names, `TaxModel(StrEnum)` for magic strings, and derived column lists (`NORMALIZED_COLUMNS`, `REPORT_COLUMNS`, `CSV_COLUMNS`).

**Strengths**: Minimal. `StrEnum` values are plain strings at runtime (`Col.GROSS_SALES == "gross_sales"`), so existing pandas code works without casting. IDE autocomplete catches typos. Single source of truth.
**Weaknesses**: No runtime validation -- only centralizes names, doesn't verify DataFrames conform.

### Design B: Typed Dataclasses (`TaxRecord`, `StateReport`)

`TaxRecord` and `StateReport` frozen dataclasses with conversion functions `dataframe_to_records()` / `records_to_dataframe()`. Module boundaries pass typed objects instead of raw DataFrames.

**Strengths**: Full type safety. IDE autocomplete on `record.gross_sales`. Schema validation at conversion time. Self-documenting function signatures.
**Weaknesses**: Materialization cost (N Python objects per N rows). Two representations to keep in sync (dataclass fields + COLUMNS list). Pandas convenience lost at boundaries.

### Design C: DataFrame Schema Validation

`DataFrameSchema` dataclass with `validate(df)` method checking column presence, dtypes, and nulls. Schemas `NORMALIZED_ORDERS` and `AGGREGATED_REPORT` defined as instances. `validate()` called at every module boundary.

**Strengths**: Fail-fast on schema drift with clear error messages. Keeps DataFrames (no materialization cost). Catches dtype issues (e.g., order_date loaded as string after CSV round-trip).
**Weaknesses**: Runtime overhead (minor). Strictness can bite during development (extra columns rejected).

## Recommended Approach: Design A (StrEnum Constants)

```python
# amazon_taxes/schema.py

from enum import StrEnum

class Col(StrEnum):
    ORDER_ID = "order_id"
    ORDER_DATE = "order_date"
    SHIP_TO_STATE = "ship_to_state"
    GROSS_SALES = "gross_sales"
    TAX_COLLECTED_MF = "tax_collected_marketplace"
    TAX_COLLECTION_MODEL = "tax_collection_model"
    STATE = "state"
    MF_SALES = "mf_sales"
    TAXABLE_SALES = "taxable_sales"
    TAX_OWED = "tax_owed"
    PERIOD = "period"

class TaxModel(StrEnum):
    MARKETPLACE_FACILITATOR = "MarketplaceFacilitator"

NORMALIZED_COLUMNS: list[str] = [
    Col.ORDER_ID, Col.ORDER_DATE, Col.SHIP_TO_STATE,
    Col.GROSS_SALES, Col.TAX_COLLECTED_MF, Col.TAX_COLLECTION_MODEL,
]

REPORT_COLUMNS: list[str] = [
    Col.STATE, Col.GROSS_SALES, Col.MF_SALES,
    Col.TAXABLE_SALES, Col.TAX_COLLECTED_MF, Col.TAX_OWED,
]

CSV_COLUMNS: list[str] = [
    Col.STATE, Col.PERIOD, Col.GROSS_SALES, Col.MF_SALES,
    Col.TAXABLE_SALES, Col.TAX_COLLECTED_MF, Col.TAX_OWED,
]
```

**Why Design A over B or C**: For a ~400-line project with thousands of rows (not millions), Design A gives 80% of the safety (centralized names, IDE autocomplete, refactor support) with 0% runtime overhead and minimal migration. Design B's materialization cost and dual-representation complexity aren't justified. Design C's runtime validation is valuable but can be layered on top of A later if needed -- A is the prerequisite for both B and C.

## Dependency Strategy

**Category 1: Pure in-process.** `schema.py` imports only `enum` from stdlib. Zero dependency on pandas, click, or any project module. The dependency arrow is strictly one-directional:

```
schema.py  <--  loaders.py
           <--  aggregator.py
           <--  output.py
```

## Testing Strategy

### New boundary tests to write
- `test_schema.py`: Verify `NORMALIZED_COLUMNS`, `REPORT_COLUMNS`, `CSV_COLUMNS` contain expected entries (guards against accidental deletion)
- Existing tests that check `list(df.columns) == NORMALIZED_COLUMNS` now import from `schema.py`

### Old tests to replace
- None deleted -- existing tests continue working since `StrEnum` values equal their string values

### Test environment needs
- None -- pure constants, no fixtures needed

## Implementation Recommendations

### What the module should own
- All column name definitions for both schemas (normalized + aggregated)
- All magic string values (tax collection model labels)
- Ordered column lists for each output context (table, CSV, normalized)

### What it should hide
- Nothing -- this is a pure constants module. Transparency is the point.

### What it should expose
- `Col` enum, `TaxModel` enum
- `NORMALIZED_COLUMNS`, `REPORT_COLUMNS`, `CSV_COLUMNS` lists

### Migration path
1. Create `amazon_taxes/schema.py`
2. Update `loaders.py`: delete local `NORMALIZED_COLUMNS`, import from schema, use `Col.X` in rename maps
3. Update `aggregator.py`: replace all bare column strings with `Col.X`, replace `"MarketplaceFacilitator"` with `TaxModel.MARKETPLACE_FACILITATOR`
4. Update `output.py`: replace hardcoded column lists with `REPORT_COLUMNS` / `CSV_COLUMNS`
5. Update tests to import from `schema` where they reference column names

### Dependency ordering
- **Must be done before RFC-001** (pipeline unification) since the pipeline will reference schema constants
- Independent of RFC-003 (click decoupling) and RFC-004 (period consolidation)
