# Replacement Approaches Evaluated

> Four technical approaches to building an internal sales tax compliance system that replaces TaxJar for an Amazon seller business. Each approach is evaluated on cost, accuracy, maintenance burden, and completeness. **Key finding: Approach B (Amazon's own data) combined with TaxCloud (Approach A2) forms the most practical hybrid strategy.**

## Context

As established in [06-amazon-marketplace-facilitator.md](./06-amazon-marketplace-facilitator.md), Amazon already calculates, collects, and remits sales tax in all 45 sales tax states plus DC. The problem we are solving is **compliance reporting and filing automation**, not real-time tax calculation. This reframes the evaluation: approaches that excel at reporting, reconciliation, and filing carry more weight than those focused purely on rate lookups.

---

## Approach A: Build on Top of a Free/Cheap Tax Rate API

Use a third-party API for tax rate lookups and build the compliance/filing layer ourselves.

### Option A1: zip.tax

**Pricing (as of 2026):**

| Plan | Monthly Cost | Included Calls | Overage |
|---|---|---|---|
| Starter | Free | 100 | Not available |
| Growth | $29/mo | 10,000 | $0.024/call |
| Pro | $39/mo | 50,000 | $0.001/call |

**Capabilities:**
- Address-level US sales tax rates (not just ZIP)
- Returns state, county, city, and special district breakdowns
- REST API with JSON responses
- Covers all 50 states

**Limitations:**
- Rate lookup only -- no transaction tracking, filing, or nexus analysis
- No product taxability rules (everything taxed at the general rate)
- No exemption certificate management
- No historical rate lookups for reconciliation
- 100 free calls/month is insufficient for any production use

**Assessment:** Useful as a rate-check utility for spot verification but not a foundation for a compliance system. The $29-39/mo cost is modest but buys only one piece of a much larger puzzle.

### Option A2: TaxCloud (SST Certified Service Provider)

**This is the standout option in the API category.**

TaxCloud is a **Certified Service Provider (CSP)** under the Streamlined Sales Tax (SST) agreement. This means 24 member states subsidize TaxCloud's services for merchants, making core functionality **completely free** in those states.

**SST Member States (24 -- free calculation, filing, and remittance):**
AR, GA, IN, IA, KS, KY, MI, MN, NE, NV, NJ, NC, ND, OH, OK, RI, SD, TN, UT, VT, WA, WV, WI, WY

**Free services in SST states:**
- Sales tax registration assistance
- Real-time tax calculation (address-level)
- Return filing and remittance
- Audit defense support
- Exemption certificate management
- Product taxability classification (TICs -- Taxability Information Codes)

**Paid services for non-SST states:**
- Filing fee: $39-$45 per state per filing period
- Non-SST states that matter most: **CA, TX, NY, FL, IL, PA, MA, CT, AZ, CO**
- If filing monthly in 10 non-SST states: ~$400-$450/month ($4,800-$5,400/year)
- If filing quarterly in 10 non-SST states: ~$400-$450/quarter ($1,600-$1,800/year)

**API access:**
- Requires Premium plan (pricing not publicly listed; historically included with CSP enrollment)
- REST API for tax calculation, transaction recording, and exemption management
- Supports batch operations

**Key advantages over TaxJar:**
- Free in 24 states vs. TaxJar's $99+/month starting price
- Includes filing and remittance (TaxJar AutoFile was $24.95/state/month)
- State-subsidized model ensures long-term viability
- Product taxability via TIC codes covers most e-commerce scenarios

**Limitations:**
- Non-SST state filing costs add up for sellers with broad nexus
- Premium plan pricing for API access is opaque
- Less polished UI/UX compared to TaxJar
- Amazon integration not as turnkey as TaxJar's was

**Assessment:** TaxCloud is the strongest single option. The free SST coverage alone handles roughly half the states, and the filing infrastructure covers the rest at a fraction of TaxJar's cost. The main work is building the Amazon data pipeline to feed transactions into TaxCloud.

### Option A3: Avalara Free TaxRates

**Pricing:**
- Free CSV downloads by state (email delivery, state-level combined rates only)
- Free TaxRates API: 90-day trial, then severely rate-limited
- Full AvaTax platform: averages ~$19,000/year for mid-market (100K+ transactions)
- AvaTax Basic starts at ~$5,000/year but still far exceeds TaxJar pricing

**Capabilities (free tier):**
- Combined state+local rates by ZIP code (CSV format)
- Monthly updates via email
- No address-level granularity
- No real-time API after trial

**Capabilities (paid AvaTax):**
- Address-level calculation with rooftop-level geocoding
- Product taxability rules (largest database in the industry)
- Exemption certificate management (CertCapture)
- Filing and remittance (Avalara Returns)
- Multi-channel, multi-country support

**Limitations of free tier:**
- Combined rates mask the state/county/city/district breakdown needed for filing
- ZIP-level accuracy is insufficient (ZIP codes cross jurisdiction boundaries)
- No API access after 90 days
- Essentially a lead-generation tool for paid AvaTax

**Assessment:** The free tier is a non-starter for a production system. Paid AvaTax is enterprise-grade but at $19K/year it costs more than TaxJar did, defeating the purpose. Only worth considering if the business scales to a point where the cost is justified.

### Option A4: API Ninjas Sales Tax

**Pricing:**
- Free tier: limited calls (exact limits not publicly documented)
- Basic: $9.99/mo (10K calls)
- Pro: $29.99/mo (50K calls)
- Business: $39.99/mo (100K calls)

**Capabilities:**
- ZIP-level tax rate lookups
- Returns federal (0%), state, county, city breakdowns
- Simple REST API with API key auth

**Limitations:**
- No address-level granularity (ZIP only)
- No product taxability rules (treats everything as fully taxable)
- No special district rates (can miss 1-3% in some California jurisdictions)
- No transaction recording, filing, or compliance features
- No exemption handling
- Minimal documentation on methodology and data sources

**Assessment:** Too basic for a compliance system. The lack of address-level accuracy and product taxability makes it suitable only for rough estimates. Not recommended.

### What You'd Still Need to Build With Any API Approach

Even with the best rate API, a complete TaxJar replacement requires:

| Component | Description | Effort |
|---|---|---|
| **Transaction aggregation** | Pull sales data from Amazon (and other channels), normalize, store | Medium |
| **Nexus tracking** | Monitor FBA inventory locations, economic nexus thresholds by state | Medium |
| **Product taxability** | Map ASINs/SKUs to tax categories (clothing, food, digital, etc.) | High (unless TaxCloud TICs used) |
| **Return preparation** | Generate state-specific filing formats from aggregated data | High |
| **Filing automation** | Submit returns to 45+ state portals (or use a service like TaxCloud) | Very High (or outsource) |
| **Exemption certificates** | Store, validate, and apply exemption docs | Medium |
| **Reconciliation** | Match Amazon-collected tax against state filing expectations | Medium |
| **Compliance calendar** | Track filing deadlines (monthly/quarterly/annual vary by state and revenue) | Low |

### Approach A Verdict

**TaxCloud (A2) is the clear winner** for a hybrid approach. It eliminates the need to build filing automation, product taxability, and exemption management from scratch. The free SST coverage is unmatched. The recommended path: use TaxCloud for filing/remittance in SST states, pay $39-$45/filing for non-SST states, and build a data pipeline from Amazon into TaxCloud.

zip.tax (A1) could serve as a secondary rate-verification tool. Avalara (A3) and API Ninjas (A4) do not offer enough value at their respective price points.

---

## Approach B: Use Amazon's Own Tax Reports/Data

Since Amazon already calculates and collects sales tax on all marketplace orders, the most direct approach is to pull Amazon's own tax data and build compliance tooling on top of it.

### Available Amazon Data Sources

#### 1. GET_FLAT_FILE_SALES_TAX_DATA Report

The richest single source of Amazon tax data:

- **Columns:** 48 fields including order ID, ASIN, quantity, item price, item tax, shipping price, shipping tax, gift wrap price, gift wrap tax, jurisdiction breakdowns (state/county/city/district), marketplace facilitator flag
- **Granularity:** Line-item level per order
- **Frequency:** Available daily, can request date ranges
- **Access:** Seller Central Reports API (SP-API `createReport` endpoint)
- **Report type:** `GET_FLAT_FILE_SALES_TAX_DATA`
- **Key fields for compliance:**
  - `tax-collection-model` (MarketplaceFacilitator vs. Standard)
  - `our-price-tax` and `shipping-tax` (what Amazon collected)
  - `state`, `county`, `city` (jurisdiction breakdown)
  - `tax-collection-responsibility` (who is liable)

#### 2. Settlement Reports (SP-API)

- Bi-weekly financial summaries including tax amounts
- Ties to actual disbursements (what Amazon deposited)
- Useful for reconciliation against bank statements
- Report type: `GET_V2_SETTLEMENT_REPORT_DATA_FLAT_FILE`

#### 3. Orders API (SP-API)

- `TaxCollection` object on each order item
- Shows `Model` (MarketplaceFacilitator) and `ResponsibleParty`
- Real-time access to individual orders
- Rate limited: 1 request per second burst, 1 request per 2 seconds sustained

#### 4. Finances API (SP-API)

- `MarketplaceFacilitatorTax` breakdown per financial event
- Shows tax collected at state/county/city/district level
- Links to settlement periods
- Useful for matching tax collected to specific financial events

### SP-API Costs and Access (2026)

| Item | Cost |
|---|---|
| SP-API registration | Free (requires Amazon Professional Seller account, $39.99/mo) |
| API usage -- basic tier | 2.5M GET calls/month included |
| API usage -- overage | $0.0006 per call beyond basic tier |
| Developer registration fee | $1,400/year (required for custom app access as of 2025) |
| Report generation | No per-report cost (included in API quota) |

**Total annual API cost:** ~$1,400/year (developer fee) + $480/year (Professional Seller, already paid) = **$1,880/year for data access**

### What You Can Build With Amazon Data

**Tier 1 -- Core compliance (2-4 weeks of development):**
- Automated daily/weekly pull of tax reports
- State-by-state aggregation of sales and tax collected
- Nexus threshold monitoring (economic nexus: typically $100K sales or 200 transactions)
- FBA inventory location tracking (physical nexus via `GET_FBA_FULFILLMENT_CURRENT_INVENTORY_DATA`)
- Filing-ready summaries by state and period

**Tier 2 -- Advanced compliance (4-8 weeks of development):**
- Reconciliation: compare Amazon-collected tax vs. expected tax (catch discrepancies)
- Multi-period trend analysis for nexus forecasting
- Automated zero-return preparation for states where Amazon collected everything
- Integration with state filing portals (varies by state; many now accept CSV uploads)
- Compliance calendar with deadline alerts

**Tier 3 -- Full automation (8-16 weeks of development):**
- Automated filing via state portals (screen scraping or APIs where available)
- Penalty/interest calculators for late filings
- Audit-ready documentation packages
- Multi-channel aggregation (if expanding beyond Amazon)

### Critical Gap: Amazon Does NOT File Your Returns

This is the single most important limitation. Amazon:
- DOES calculate the correct tax rate
- DOES collect the tax from buyers
- DOES remit the tax to states on your behalf (as marketplace facilitator)
- DOES provide detailed reports of everything it collected

But Amazon does **NOT**:
- File your sales tax returns
- Register you with state tax authorities
- Monitor your nexus obligations
- Prepare zero-dollar returns in states where it collected everything
- Handle audit correspondence

**Many states require you to file returns even if Amazon collected and remitted 100% of the tax.** Failure to file can result in penalties, interest, and loss of good standing.

### Approach B Verdict

**Highest-value, lowest-effort approach for Amazon-only sellers.** Amazon's data is authoritative (it is the system of record for what was actually collected), free to access beyond the SP-API developer fee, and granular enough for full compliance reporting.

The main gap -- filing automation -- can be addressed by:
1. Combining with TaxCloud (Approach A2) for automated filing
2. Using a CPA/tax filing service for manual filing (~$25-50/state/filing)
3. Building filing automation incrementally (start with CSV exports for manual upload, automate over time)

This is the recommended foundation for the system.

---

## Approach C: Integrate with State Tax Authority APIs Directly

Cut out all intermediaries and pull tax rates and filing data directly from state governments.

### Current State of Government APIs

**The hard truth: most states do NOT offer REST APIs for tax rate lookups or electronic filing.**

#### SST States (24 states -- structured data available)

The Streamlined Sales Tax agreement requires member states to publish rate and boundary files:

- **Format:** CSV (comma-delimited)
- **Update cadence:** Quarterly (posted first day of the month before each quarter)
- **Content:** ZIP code to jurisdiction mapping, jurisdiction to rate mapping
- **Cost:** Free
- **Download:** [streamlinedsalestax.org](https://www.streamlinedsalestax.org/Shared-Pages/rate-and-boundary-files)

This covers: AR, GA, IN, IA, KS, KY, MI, MN, NE, NV, NJ, NC, ND, OH, OK, RI, SD, TN, UT, VT, WA, WV, WI, WY

#### Notable Non-SST States (biggest, most complex)

These six states represent a disproportionate share of sales tax complexity and revenue. None are SST members:

| State | Jurisdictions | Home Rule? | Data Availability |
|---|---|---|---|
| **California** | 2,500+ special districts | No (state-administered) | BOE publishes rate tables (PDF/Excel), quarterly |
| **Texas** | 1,500+ jurisdictions | No (state-administered) | Comptroller publishes rate files (text format) |
| **New York** | 60+ jurisdictions | Yes (local administration) | DTF publishes quarterly rate tables |
| **Florida** | 67 counties + discretionary surtaxes | No | DOR publishes rate tables (PDF) |
| **Illinois** | 6,000+ combinations (home rule cities) | Yes (home rule) | Rate finder on IDOR website (no bulk download) |
| **Pennsylvania** | 70+ jurisdictions | Limited | DOR publishes rate tables |

**Home rule** states (IL, CO, parts of NY) are the hardest: local jurisdictions set their own rates and can change them independently of the state. Some require separate local registration and filing.

#### Washington State: A Bright Spot

Washington uniquely offers:
- **Sales tax rate library with full source code** (Apache 2.0 license)
- Updated quarterly by the Department of Revenue
- Address-level accuracy using geocoding
- The only state to provide a production-ready open-source rate lookup solution
- Available at: [dor.wa.gov](https://dor.wa.gov/washington-sales-tax-rate-library-source-code)

### What You'd Need to Build

| Component | Description | Effort |
|---|---|---|
| **Quarterly ETL pipeline** | Download, parse, and load SST rate/boundary files | Low-Medium |
| **Non-SST data collection** | Custom scrapers/parsers for CA, TX, NY, FL, IL, PA rate publications | High |
| **Geocoding integration** | Address-to-jurisdiction mapping (Google Maps, Smarty, etc.) | Medium |
| **Rate change monitoring** | Detect and apply mid-quarter rate changes in non-SST states | High |
| **Jurisdiction boundary mapping** | ZIP codes cross boundaries; need polygon/geocode-based resolution | Very High |
| **Filing format generators** | Each state has unique return formats, schedules, and submission methods | Very High |

### Filing Submission Methods by State

| Method | States | Automation Feasibility |
|---|---|---|
| Web portal (manual entry) | ~30 states | Low (screen scraping, fragile) |
| CSV/XML upload | ~10 states | Medium (format varies) |
| EDI/electronic filing | ~5 states | Medium (requires enrollment) |
| Paper only | ~2-3 states | None |
| Third-party mandated (e.g., GenTax) | Varies | Requires vendor relationship |

### Approach C Verdict

**Partial solution at best.** The SST files cover 24 states adequately for rate lookups but miss the six largest, most complex states (CA, TX, NY, FL, IL, PA). Building custom data pipelines for each of those states is a multi-month engineering project with ongoing quarterly maintenance.

The filing side is even worse: there is no standardized electronic filing protocol across states, and building/maintaining scrapers for 45+ web portals is a maintenance nightmare.

**Recommended only as a supplemental data source** for validation/reconciliation, not as the primary approach. The SST quarterly files are worth ingesting for reference, but relying on state-by-state data collection as the core strategy is not viable for a small team.

---

## Approach D: Maintain a Local Tax Rate Database

Download or purchase a comprehensive tax rate dataset and host it locally for lookups and reconciliation.

### Available Data Sources

#### SalesTaxHandbook ($60/month)

- **Coverage:** All 50 states, all jurisdictions
- **Granularity:** ZIP-level rates with state/county/city/district breakdown
- **Updates:** Monthly
- **Format:** CSV download
- **Includes:** Rate effective dates, jurisdiction names, FIPS codes

#### SST Rate Files (Free)

- **Coverage:** 24 SST member states only
- **Granularity:** ZIP+4-level in some states, ZIP-level in others
- **Updates:** Quarterly
- **Format:** CSV
- **Limitation:** No data for CA, TX, NY, FL, IL, PA, and 17 other non-SST states

#### US Census TIGER/Line Shapefiles (Free)

- **Coverage:** All US jurisdictions (ZCTA boundaries)
- **Use case:** Mapping addresses to census geographies
- **Limitation:** Not tax-specific; requires combining with rate data
- **Updated:** Annually

### The Fundamental Problem: ZIP Codes vs. Tax Boundaries

**ZIP codes do not align with tax jurisdiction boundaries.** This is the single biggest accuracy problem with any local database approach.

Real-world examples:
- **ZIP 80129** (Highlands Ranch, CO) spans parts of Douglas County and unincorporated areas with different rates
- **ZIP 10001** (New York, NY) can have different rates on different blocks due to special taxing districts
- **ZIP 95014** (Cupertino, CA) spans multiple special districts with different combined rates
- A single ZIP code can contain **2-5 different tax rates** depending on exact address

**To achieve address-level accuracy, you need geocoding:**
1. Convert the address to latitude/longitude (Google Maps API: $5/1000 requests, Smarty: $0.01/lookup)
2. Perform a point-in-polygon lookup against tax jurisdiction boundaries
3. Sum applicable rates from all overlapping jurisdictions (state + county + city + special districts)

This effectively means you are building your own tax rate engine, which is what TaxJar and Avalara are.

### Scale of the Problem

| Metric | Value |
|---|---|
| Total US tax jurisdictions | 12,400+ |
| Rate changes per year | ~681 (average over 2020-2025) |
| New jurisdictions per year | ~335 |
| Jurisdictions dissolved per year | ~50 |
| States with special taxing districts | 38 |
| Maximum overlapping jurisdictions at a single address | 7 (parts of Colorado and Louisiana) |

### Maintenance Requirements

If maintaining your own local database:

- **Monthly:** Ingest SalesTaxHandbook updates ($60/mo), validate against previous month, flag anomalies
- **Quarterly:** Ingest SST boundary file updates, reconcile with SalesTaxHandbook, update jurisdiction mappings
- **Ad hoc:** Handle mid-cycle rate changes (announced with as little as 30 days notice in some states)
- **Annually:** Reconcile against state-published annual rate summaries, update geocoding data
- **Estimated engineering time:** 4-8 hours/month ongoing maintenance

### When a Local Database Makes Sense

Despite the limitations, a local database is valuable for:

1. **Reconciliation:** Compare Amazon's collected rates against expected rates to catch errors
2. **Nexus analysis:** Aggregate sales by jurisdiction without making API calls
3. **Reporting:** Generate state/jurisdiction-level summaries for filing preparation
4. **Offline access:** Rate lookups without external API dependency
5. **Cost control:** No per-call API charges for high-volume lookups

It does **not** make sense for:
1. **Real-time checkout calculation** (ZIP-level accuracy is legally insufficient in many states)
2. **Replacing a purpose-built tax engine** (the maintenance burden exceeds the cost savings)
3. **Product taxability** (a rate database says nothing about what is taxable)

### Approach D Verdict

**Feasible but high-maintenance.** A local database is a good supporting component for reconciliation and reporting but should not be the primary tax determination method. The ZIP-to-jurisdiction mismatch problem means you will always have accuracy gaps without geocoding, and adding geocoding means you are effectively rebuilding what the commercial APIs already do.

**Recommended as a secondary data store** used for offline analysis, reconciliation against Amazon data, and nexus threshold monitoring -- not as the authoritative rate source.

---

## Comparison Matrix

| Criterion | A1: zip.tax | A2: TaxCloud | A3: Avalara Free | A4: API Ninjas | B: Amazon Data | C: State APIs Direct | D: Local Database |
|---|---|---|---|---|---|---|---|
| **Annual Cost** | $350-$470 | $0 (SST) + $1,600-$5,400 (non-SST filing) | $0 (limited) / $19K (full) | $120-$480 | $1,400-$1,880 (SP-API) | $0 (data) + dev cost | $720 (SalesTaxHandbook) |
| **Rate Accuracy** | Address-level | Address-level | ZIP/state only (free) | ZIP-level | N/A (Amazon calculates) | ZIP-level (SST), varies (others) | ZIP-level |
| **State Coverage** | All 50 | All 50 | All 50 (limited detail) | All 50 | All 45 + DC (Amazon sales) | 24 SST + manual | All 50 (with SalesTaxHandbook) |
| **Filing Support** | None | Full (SST free, others paid) | None (free) / Full (paid) | None | None | None (DIY) | None |
| **Nexus Tracking** | None | Basic | None | None | Build from FBA data | None | Build from aggregated data |
| **Product Taxability** | None | Yes (TIC codes) | None (free) / Yes (paid) | None | Amazon handles it | None | None |
| **Exemption Certs** | None | Yes | None (free) / Yes (paid) | None | None | None | None |
| **Setup Effort** | Low (API integration) | Medium (API + data pipeline) | Low (CSV download) | Low (API integration) | Medium-High (SP-API pipeline) | Very High (50-state ETL) | Medium (data ingestion) |
| **Maintenance** | None (SaaS) | Low (SaaS) | None / Low | None (SaaS) | Medium (pipeline monitoring) | Very High (quarterly updates x 50) | Medium (monthly updates) |
| **Scalability** | API limits | Good | Poor (free) / Excellent (paid) | API limits | Excellent (batch reports) | Poor (manual processes) | Excellent (local data) |

## Recommended Strategy: B + A2 Hybrid

The optimal approach combines the strengths of two approaches:

### Foundation: Approach B (Amazon Data)
- Pull tax reports via SP-API as the authoritative record of what was collected
- Build transaction aggregation, nexus monitoring, and reconciliation on this data
- This is the system of record -- Amazon calculated and collected the tax

### Filing Layer: Approach A2 (TaxCloud)
- Feed Amazon transaction data into TaxCloud for automated filing
- Free filing in 24 SST states
- Paid filing ($39-$45/state) for non-SST states
- Leverage TaxCloud's exemption certificate management if needed

### Supplemental: Approach D (Local Database)
- Ingest SST quarterly files (free) and optionally SalesTaxHandbook ($60/mo)
- Use for reconciliation: compare Amazon-collected rates against expected rates
- Use for nexus threshold monitoring without API calls

### What This Hybrid Costs

| Component | Annual Cost |
|---|---|
| SP-API developer fee | $1,400 |
| TaxCloud SST filing (24 states) | $0 |
| TaxCloud non-SST filing (est. 10 states, quarterly) | $1,600-$1,800 |
| SalesTaxHandbook (optional, for reconciliation) | $720 |
| **Total** | **$3,000-$3,920/year** |

Compare to TaxJar: $99/mo base + $24.95/state/month AutoFile = approximately $15,000-$20,000/year for a seller filing in 20+ states.

**Estimated savings: $11,000-$17,000/year.**

---

## Sources

- [zip.tax API Documentation](https://www.zip.tax/)
- [TaxCloud -- Certified Service Provider](https://taxcloud.com/streamlined-sales-tax-csp-provider/)
- [TaxCloud Pricing](https://taxcloud.com/pricing/)
- [Avalara Free Tax Rates](https://www.avalara.com/taxrates/en/download-tax-tables.html)
- [Avalara AvaTax Pricing](https://www.avalara.com/us/en/products/calculations.html)
- [API Ninjas Sales Tax API](https://api-ninjas.com/api/salestax)
- [Amazon SP-API Documentation](https://developer-docs.amazon.com/sp-api/)
- [Amazon SP-API Reports Reference](https://developer-docs.amazon.com/sp-api/docs/reports-api-v2021-06-30-reference)
- [Amazon Marketplace Tax Collection](https://www.amazon.com/gp/help/customer/display.html?nodeId=202211260)
- [SST Rate and Boundary Files](https://www.streamlinedsalestax.org/Shared-Pages/rate-and-boundary-files)
- [SST Member States](https://www.streamlinedsalestax.org/Shared-Pages/about-us)
- [Washington State Tax Rate Library Source Code](https://dor.wa.gov/washington-sales-tax-rate-library-source-code)
- [SalesTaxHandbook Data Downloads](https://www.salestaxhandbook.com/data)
- [US Census TIGER/Line Shapefiles](https://www.census.gov/geographies/mapping-files/time-series/geo/tiger-line-file.html)
- [Smarty Address Geocoding](https://www.smarty.com/)
- [Vertex Tax Rate Changes Report 2024](https://www.vertexinc.com/resources/resource-library/2024-midyear-tax-rates-report)
