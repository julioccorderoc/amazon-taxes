# Amazon as Marketplace Facilitator

> This is the single most important finding: Amazon already handles tax calculation, collection, and remittance in ALL 45 sales tax states. This dramatically reduces the scope of what we need to build.

## Current Status

As of January 2023 (when Missouri joined), **Amazon collects and remits sales tax in all 45 states with sales tax** plus DC.

Amazon:
- Calculates the tax rate (address-level accuracy)
- Collects tax from buyers at checkout
- Remits collected tax to states
- Files marketplace facilitator returns

## What This Means for Amazon Sellers

### If You ONLY Sell Through Amazon

You do **NOT** need a tool like TaxJar for:
- Tax calculation (Amazon does it)
- Tax collection (Amazon does it)
- Tax remittance (Amazon does it)

You **MAY** still need:
- Filing your own sales tax returns in states where you have nexus (many states require this even though Amazon remitted)
- Nexus monitoring (FBA inventory creates physical nexus)
- Record keeping / reconciliation

### If You Sell on Multiple Channels (Amazon + Shopify + Own Site)

You still need:
- Tax calculation for non-Amazon channels
- Tax collection on your own site
- Filing that combines all channels
- Nexus tracking across all channels

## State Filing Requirements (Even When Amazon Collects)

This is the critical compliance gap:

### States That Require Filing
- **Most states** require sellers to file returns even if all tax was collected by Amazon
- These are often "zero returns" or returns showing marketplace-collected amounts
- **Failure to file can trigger penalties and audit risk**

### States With Exceptions
- Some states (e.g., SD) offer an **affidavit option** where marketplace-only sellers can declare they only sell through facilitators, reducing filing requirements
- States like PA, NM, SD say to wait until economic nexus thresholds are crossed before registering

### Registration Requirements
- Many states require sellers to **register for a sales tax permit** in states where they have nexus
- Amazon has fulfillment centers in **25+ states** -- FBA inventory there = physical nexus
- States like GA, KY, NJ explicitly require a sales tax account if Amazon stores your products there

## What a Filing Tool Still Provides

For marketplace-only Amazon sellers, the remaining value of TaxJar or a replacement:

1. **Automated return filing** -- filing $0 or marketplace-collected amounts with each state
2. **Nexus monitoring** -- tracking which states you have nexus in due to FBA inventory
3. **Reconciliation** -- matching Amazon's collected tax data with state filing requirements
4. **Compliance calendar** -- different states have monthly, quarterly, or annual deadlines

## Key Insight for Our Build

> The problem we're actually solving is NOT tax calculation. It's **compliance reporting and filing automation** for an Amazon seller who needs to track nexus, pull Amazon's tax data, and either auto-file or prepare filings.

This dramatically simplifies our build compared to replicating TaxJar's full feature set.

## Sources
- [Amazon Marketplace Tax Collection](https://www.amazon.com/gp/help/customer/display.html?nodeId=202211260)
- [Avalara: State-by-State Marketplace Facilitator Laws](https://www.avalara.com/us/en/learn/guides/state-by-state-guide-to-marketplace-facilitator-laws.html)
- [TaxJar: Marketplace Facilitator Laws](https://www.taxjar.com/sales-tax/marketplace-facilitator-laws)
- [LedgerGurus: Sales Tax for Amazon Sellers](https://ledgergurus.com/sales-tax-for-amazon-sellers/)
- [TaxJar: Can I Cancel My Sales Tax Permits?](https://www.taxjar.com/blog/file/i-only-sell-on-marketplaces-can-i-cancel-my-sales-tax-permits)
