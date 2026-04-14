# Downloading Sales Tax Reports from Seller Central

## Where to Find It

1. Log into [Seller Central](https://sellercentral.amazon.com)
2. Go to **Reports > Tax Document Library**
3. Click **Generate a Tax Report**

## Report Types

Amazon offers three report types. **Use the Combined report** — it's the most complete.

| Report Type | What It Contains | Use This? |
| --- | --- | --- |
| **Combined Sales Tax Report** | Shipments + refunds + returns, both marketplace-facilitated and seller-collected | **Yes** |
| Marketplace Tax Collection Report | Only marketplace-facilitated shipments (no refunds, no seller-collected) | No |
| Sales Tax Report | Only seller-collected transactions | No |

The Combined report includes all transaction types (`SHIPMENT`, `REFUND`, `RETURN`, `TAXONLYREFUND`) and all tax collection models (`MarketplaceFacilitator`, `Standard`). The other two are subsets.

## Generating the Report

In the "Generate sales tax report" dialog:

- **Report type**: Combined Sales Tax Report
- **Select reporting range**: Custom
- **From / To**: Set to cover the period you need (e.g., 1/1/2026 to 3/31/2026 for Q1)
- **Filter report by**: United States (All States)

Click **Generate**. The report may take a few minutes for large date ranges. Download the CSV when ready.

## File Naming

Seller Central names files like:

```text
2026Jan1-2026Apr1_CustomCombinedTax.csv
```

You can rename them if you want, but the tool auto-detects the format from headers, not filenames.

## Importing into amazon-taxes

```bash
# Import the downloaded CSV
uv run amazon-taxes import <path-to-csv> --quarter Q1-2026

# Generate your filing report
uv run amazon-taxes report --states WA,NC,GA,OH,MN --quarter Q1-2026
```

The import command normalizes the CSV into a cached file at `data/sales_tax_<period>.csv`. Running import again for the same period overwrites the cached data.

## Date Range Tips

- Download a range slightly wider than your filing period. The tool filters by order date during report generation, so extra rows are harmless.
- For quarterly filings: download the full quarter (e.g., Jan 1 - Mar 31).
- For annual filings: download the full year, or import quarterly CSVs one at a time — each import overwrites the cache for that period.

## Quarterly Filing Checklist

1. Download Combined Sales Tax Report for the quarter from Seller Central
2. `uv run amazon-taxes import <file> --quarter Q1-2026`
3. `uv run amazon-taxes report --states WA,NC,GA,OH,MN --quarter Q1-2026`
4. Use the gross sales and tax collected numbers to fill in your state returns
5. For $0 returns (all marketplace-facilitated), confirm Tax Owed shows $0.00

## Validation Results (April 2026)

We validated the tool against a TaxJar NC transaction export for Q1-2026 (941 transactions).

### Summary

| Metric | amazon-taxes | TaxJar | Gap |
| --- | --- | --- | --- |
| NC Gross Sales | $26,679.68 | $26,399.35 | $280.33 (1.05%) |
| NC Tax Collected | $1,809.80 | $1,849.96 | -$40.16 |
| NC Tax Owed | $0.00 | $0.00 | $0.00 |

### Why the Gross Sales Differ

Three factors, in order of impact:

#### 1. Discount/promotion handling (fixable — see ACTIVE-PLAN.md)

The tool currently uses `TaxExclusive_Selling_Price` from Seller Central, which is the pre-discount list price. TaxJar subtracts Amazon promotions and coupons. 156 of 941 NC orders had promotions totaling $390.42 in discounts. Example: order `112-2184904-6831405` shows $34.11 in our tool but $0.00 in TaxJar (100% promotional order).

**Fix:** Change `loaders.py` to use net-of-discount selling price instead of `TaxExclusive_Selling_Price`.

#### 2. TaxJar-only transactions (not fixable via Seller Central CSV)

70 transactions (53 orders + 17 refunds, net $281.48) exist in TaxJar but not in any of the three Seller Central report types. These come from Amazon's SP-API transaction feed, which is a different data source than the downloadable CSVs. Getting SP-API access working would close this gap.

#### 3. Date attribution on returns (by design, not a bug)

Seller Central uses the **original order date** for refunds/returns. A Q4-2025 order returned in Q1-2026 appears under its December order date and gets filtered out of Q1. TaxJar uses the **return processing date**, placing the same return in Q1. This shifts small amounts between periods but nets to zero over time.

### Order-Level Comparison

Of the 941 TaxJar transactions vs our 876 normalized order lines:

- **871 orders** appear in both (93% overlap)
- **70 orders** only in TaxJar (SP-API feed data)
- **5 orders** only in ours (TaxJar may have excluded or categorized differently)
- **398 of the shared orders** have per-order sale amount differences due to discount handling

### Impact on Filing

None. Tax owed is $0.00 in both tools for all marketplace-facilitated states. The gross sales difference is informational only for $0-return filers. However, if filing ever involves non-zero tax owed, the discount fix becomes important to avoid overstating taxable sales.
