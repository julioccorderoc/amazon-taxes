# RFC-005: Silent Data Corruption Guards

## Problem

Two modules silently convert unparseable dollar amounts to $0.00 using the same pattern:

**`loaders.py`** (load_manual_csv, ~lines 52-54):
```python
for col in ("TaxExclusive_Selling_Price", "Total_Tax_Collected_By_Amazon"):
    df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
```

**`loaders.py`** (load_sp_api_tsv, ~lines 90-96):
```python
df["item-price"] = pd.to_numeric(df.get("item-price", ...), errors="coerce").fillna(0.0)
df["shipping-price"] = pd.to_numeric(df.get("shipping-price", ...), errors="coerce").fillna(0.0)
```

**`aggregator.py`** (load_report, ~lines 16-17):
```python
for col in ("gross_sales", "tax_collected_marketplace"):
    df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
```

`pd.to_numeric(errors="coerce").fillna(0.0)` turns any unparseable value ("N/A", "", malformed strings, encoding artifacts) into $0.00 **silently**. For a tax filing tool, silent data loss means incorrect tax returns filed with state agencies.

This pattern contributed to the NC Q1 2026 discrepancy investigation where figures didn't match TaxJar.

### Important nuance
Some Amazon CSV fields are **legitimately empty** (e.g., `tax_collected_marketplace` can be blank for non-marketplace-facilitator rows, `shipping-price` can be empty for digital items). The solution must handle legitimate blanks without crashing.

### Modules involved

- `amazon_taxes/loaders.py` (3 coercion sites)
- `amazon_taxes/aggregator.py` (1 coercion site)

## Designs Explored

### Design A: Strict Raise on Failure

Replace `fillna(0.0)` with an assertion that checks for NaN values after coercion and raises with row details. Empty/blank values are pre-filtered as legitimate zeros before coercion.

**Strengths**: Fail-fast guarantees data integrity. Impossible to file incorrect taxes from corrupted data.
**Weaknesses**: May reject files with minor formatting issues (trailing spaces, currency symbols). Users must clean data before import.

### Design B: Warn and Continue

Log `warnings.warn()` or `logger.warning()` with per-row details (row index, column name, original value) when coercion fails, then continue with zero fill.

**Strengths**: Pipeline keeps running. Issues are visible in logs. Good for discovery phase where data quality is unknown.
**Weaknesses**: Warnings can be ignored. Still fills zeros -- tax return could still be wrong if user doesn't read warnings.

### Design C: Coercion Report Collector

`CoercionReport` dataclass collects all failures during a pipeline run. A `coerce_numeric()` function populates it. The caller (CLI, test, agent) inspects the report and decides: abort, warn, or ignore.

**Strengths**: Caller controls the response. Structured data (not just log messages). Tests can assert on specific failures.
**Weaknesses**: Report object must be threaded through the pipeline. Adds complexity to function signatures.

## Recommended Approach: Hybrid B+C (Warn with Summary)

A `coerce_numeric()` helper that logs warnings per-row AND returns a summary count, letting the CLI display a clear data quality notice:

```python
# amazon_taxes/loaders.py (or a shared utils.py)

import logging

logger = logging.getLogger(__name__)

def coerce_numeric(
    df: pd.DataFrame,
    column: str,
    *,
    fill: float = 0.0,
    context: str = "",
) -> int:
    """Coerce a column to numeric, fill NaN, return count of coerced values.

    Logs a warning for each non-empty value that couldn't be parsed.
    Returns the number of values that were coerced to fill.
    """
    original = df[column].copy()
    df[column] = pd.to_numeric(df[column], errors="coerce")

    # Find values that became NaN but weren't originally empty/NaN
    was_present = original.notna() & (original.astype(str).str.strip() != "")
    became_nan = df[column].isna()
    coerced_mask = was_present & became_nan

    n_coerced = coerced_mask.sum()
    if n_coerced > 0:
        bad_rows = df.index[coerced_mask].tolist()[:5]  # first 5 for brevity
        bad_vals = original[coerced_mask].head(5).tolist()
        label = f"[{context}] " if context else ""
        logger.warning(
            "%s%d value(s) in '%s' could not be parsed as numeric "
            "(rows %s, values: %s). Filled with %.2f.",
            label, n_coerced, column, bad_rows, bad_vals, fill,
        )

    df[column] = df[column].fillna(fill)
    return n_coerced
```

Usage in loaders:
```python
# loaders.py -- load_manual_csv
issues = 0
issues += coerce_numeric(df, "TaxExclusive_Selling_Price", context="manual_csv")
issues += coerce_numeric(df, "Total_Tax_Collected_By_Amazon", context="manual_csv")
if issues:
    logger.warning("Total: %d value(s) coerced to zero in manual CSV import", issues)
```

Usage in CLI:
```python
# cli.py -- import command (after configuring logging to stderr)
import logging
logging.basicConfig(format="%(levelname)s: %(message)s", level=logging.WARNING, stream=sys.stderr)
```

**Why Hybrid B+C over pure A, B, or C**: Pure strict-raise (A) would reject files with legitimately empty fields, which is common in Amazon CSVs. Pure warn (B) sends messages to a log that might be ignored. Pure collector (C) adds signature complexity. The hybrid uses logging for visibility AND returns a count so callers can programmatically react (e.g., CLI shows a summary banner, tests assert `issues == 0` for clean fixtures, agent skill includes issue count in response).

The key distinction: **empty/blank values are legitimate zeros** (Amazon leaves fields blank when not applicable). Only values that are **present but unparseable** (like "N/A", "$12.50", or encoding garbage) are warnings.

## Dependency Strategy

**Category 1: Pure in-process.** Uses only stdlib `logging` and existing `pandas`. No new dependencies.

## Testing Strategy

### New boundary tests to write
- `test_coerce_numeric()` with clean data -> returns 0, no warnings
- `test_coerce_numeric()` with blank/empty values -> returns 0 (blanks are legitimate)
- `test_coerce_numeric()` with "N/A" values -> returns count, logs warning
- `test_coerce_numeric()` with mixed good/bad -> correct count, correct fill values
- Integration test: load a CSV with known bad values, verify warning count and final dollar amounts

### Old tests to replace
- None deleted -- existing tests use clean fixtures and continue passing

### Test environment needs
- `caplog` pytest fixture to capture and assert on warning messages

## Implementation Recommendations

### What the module should own
- `coerce_numeric()`: the single coercion function used everywhere
- Logging of data quality issues with row-level detail
- Distinction between "legitimately empty" (fill silently) and "present but unparseable" (warn + fill)

### What it should hide
- Coercion implementation details (how blanks are detected, how NaN originated)
- Warning message formatting

### What it should expose
- `coerce_numeric(df, column, fill=0.0, context="")` -> int (count of coerced values)
- Warning messages via `logging.getLogger(__name__)`

### Migration path
1. Create `coerce_numeric()` function (in `loaders.py` or a new `utils.py`)
2. Replace `pd.to_numeric(...).fillna(0.0)` in `loaders.load_manual_csv()` with `coerce_numeric()` calls
3. Replace in `loaders.load_sp_api_tsv()`
4. Replace in `aggregator.load_report()`
5. Add logging configuration to `cli.py` (see RFC-003 for approach)
6. Add tests with `caplog`

### Dependency ordering
- Should be done after RFC-003 (click decoupling) since that RFC establishes logging configuration
- Independent of RFC-001, RFC-002, RFC-004
