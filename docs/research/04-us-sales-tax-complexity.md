# US Sales Tax Complexity

> Understanding the scale of the problem is critical for scoping what we'd need to build. US sales tax is one of the most complex tax systems in the world.

## Scale of the Problem

- **12,414 tax jurisdictions** tracked in 2025 (Vertex data)
  - 46 state-level jurisdictions
  - 1,972 county jurisdictions
  - 7,123 city jurisdictions
  - 3,273 special district jurisdictions
- **681 rate changes** implemented in 2025 (a 10+ year high)
- **335 new taxing jurisdictions** created in 2025
- **5 states** with no sales tax: Delaware, Montana, New Hampshire, Oregon, Alaska (though Alaska allows local sales taxes)

## What Makes It Hard

### A. Origin vs. Destination Sourcing

- ~37 states use **destination-based** sourcing (tax based on buyer's address)
- ~12 states use **origin-based** sourcing (tax based on seller's address)
- Some states use **hybrid rules**:
  - California: state/county/city tax at origin, district taxes at destination
  - Ohio: origin for tangible goods, destination for services

### B. Product Taxability

Each state defines its own rules for what is taxable vs. exempt:
- **Groceries**: exempt in some states, reduced rate in others, fully taxable in a few
- **Clothing**: exempt under $110 in NY, fully taxable in most states
- **Digital goods**: varies wildly by state
- **SaaS/Software**: some states tax, others don't
- **Prepared food vs. unprepared food**: different rates

TaxJar tracks ~28 product tax categories; Avalara has hundreds to thousands of tax codes.

### C. Sales Tax Holidays

- **19 states** hold temporary exemption periods (e.g., back-to-school weekends)
- 73% of retailers report difficulty complying with sudden holiday changes
- Dates and eligible products change annually

### D. Economic Nexus Thresholds (Post-Wayfair, 2018)

The most common threshold is **$100,000 in annual sales**, but there are variations:

| Threshold | States |
|---|---|
| $100,000 (no transaction test) | ~35 states (trend direction) |
| $100,000 OR 200 transactions | HI, MN, CT |
| $500,000 | TX, CA |
| $500,000 AND 100 sales | NY |

**Trend**: States are dropping transaction thresholds. IL dropped its 200-transaction test effective Jan 1, 2026.

### E. Special Taxing Districts

These are the most technically challenging:
- Transit districts, stadium districts, tourism zones, and other special purpose districts overlay on top of city/county/state rates
- A single address can have **5+ layered tax rates**
- This is why ZIP-code-level accuracy is insufficient -- you need **rooftop-level** (address-level) accuracy

## Implications for Our Build

| Feature | Difficulty | Needed for Amazon-only? |
|---|---|---|
| Rate lookups by address | Hard (12K+ jurisdictions) | No (Amazon handles) |
| Product taxability | Hard (per-state rules) | No (Amazon handles) |
| Nexus threshold tracking | Medium (50 states, rolling periods) | Yes |
| Filing obligations by state | Medium (varies by state) | Yes |
| Special district rates | Very Hard (GIS-level geocoding) | No (Amazon handles) |
| Sales tax holidays | Medium (temporal rules) | No (Amazon handles) |

## Sources
- [Vertex Report: Record Sales Tax Changes in 2025](https://www.vertexinc.com/company/news/latest-news/vertex-report-us-sees-record-level-growth-sales-tax-rates-and-rules-changes-2025-amid-fiscal)
- [Sales Tax Institute Economic Nexus State Guide](https://www.salestaxinstitute.com/resources/economic-nexus-state-guide)
- [Avalara: Origin vs Destination Sales Tax](https://www.avalara.com/us/en/learn/whitepapers/origin-vs-destination-sales-tax.html)
- [Tax Foundation: 2026 Sales Tax Rates by State](https://taxfoundation.org/data/all/state/sales-tax-rates/)
