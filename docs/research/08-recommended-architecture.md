# Recommended Architecture

> For an Amazon seller (possibly multi-channel), the recommended approach is a **3-tier hybrid system**. Amazon already handles tax calculation, collection, and remittance as marketplace facilitator in all 45 sales tax states. The remaining problems are: **reporting, reconciliation, nexus monitoring, and filing**. This document presents the technical blueprint for solving those problems at a fraction of TaxJar's cost.

## Architecture Overview

The system is organized into three tiers, each handling a distinct responsibility:

| Tier | Purpose | Cost | Covers |
|---|---|---|---|
| **Tier 1: Amazon SP-API** | Data foundation -- pull all tax data programmatically | ~$1,400/yr (SP-API access) | 100% of Amazon marketplace tax data |
| **Tier 2: TaxCloud** | Filing + non-Amazon tax calculation | Free (SST states) + $39-45/state (non-SST) | Filing automation, non-Amazon channels |
| **Tier 3: Local Reference DB** | Reconciliation and validation | $60/mo (SalesTaxHandbook) or free (SST files) | Rate cross-checks, audit prep |

**Total estimated cost: $1,400-$2,500/year** vs. TaxJar Professional at $1,200-$22,000+/year (depending on order volume and filing count).

---

## Tier 1: Amazon SP-API as Data Foundation

The Amazon Selling Partner API (SP-API) is the authoritative source for all Amazon marketplace tax data. It replaces the deprecated MWS (Marketplace Web Service) API that TaxJar historically used.

### Key Reports

| Report Type | Report ID | Contents | Use Case |
|---|---|---|---|
| **Sales Tax Report** | `GET_FLAT_FILE_SALES_TAX_DATA` | 48 columns including tax collected, jurisdiction rates, marketplace facilitator amounts, product tax codes, ship-from/ship-to addresses | Primary tax compliance data |
| **Settlement Reports** | `GET_V2_SETTLEMENT_REPORT_DATA_FLAT_FILE` | Financial settlement data including tax amounts, fees, refunds | Reconciliation with bank deposits |
| **Financial Events** | Financial Events API (`GET /finances/v0/financialEvents`) | Order-level financial breakdowns | Real-time transaction monitoring |
| **FBA Inventory** | `GET_FBA_MYI_ALL_INVENTORY` | Current inventory by fulfillment center | Physical nexus determination |
| **FBA Fulfillment** | `GET_FBA_FULFILLMENT_CUSTOMER_SHIPMENT_DATA` | Shipment details including FC location | Nexus tracking by state |

### Sales Tax Report Detail (GET_FLAT_FILE_SALES_TAX_DATA)

This is the most critical report. Its 48 columns include:

- `order-id`, `order-date`, `fulfillment-channel` (MFN/AFN)
- `ship-to-city`, `ship-to-state`, `ship-to-zip`, `ship-to-country`
- `product-tax-code` (Amazon's tax categorization)
- `tax-collection-model` (MarketplaceFacilitator vs. Standard)
- `marketplace-facilitator-tax` (amount Amazon collected and will remit)
- `our-price-tax` (tax on product price)
- `shipping-tax` (tax on shipping charges)
- `gift-wrap-tax` (tax on gift wrap)
- `tax-jurisdiction-level` (State, County, City, District)
- `tax-jurisdiction-name`, `tax-jurisdiction-rate`
- `combined-tax-rate` (sum of all jurisdiction rates)

### SP-API Access and Costs

| Plan | Monthly GET Calls | Cost | Includes |
|---|---|---|---|
| **Basic** | 2,500,000 | ~$1,400/yr | Reports API, Finances API, FBA Inventory |
| **Professional** | Higher limits | Negotiated | Additional APIs |

For a typical Amazon seller pulling daily/weekly reports, the Basic tier is more than sufficient. A single report request uses 1 GET call; the report itself (once generated) is a single download.

### Python Implementation

The recommended library is `python-amazon-sp-api`:

```bash
pip install python-amazon-sp-api
```

```python
from sp_api.api import Reports, Finances
from sp_api.base import Marketplaces, ReportType
import pandas as pd

# Configure credentials (stored in environment variables or AWS Secrets Manager)
credentials = {
    "refresh_token": "YOUR_REFRESH_TOKEN",
    "lwa_app_id": "YOUR_LWA_APP_ID",
    "lwa_client_secret": "YOUR_LWA_CLIENT_SECRET",
    "aws_access_key": "YOUR_AWS_ACCESS_KEY",
    "aws_secret_key": "YOUR_AWS_SECRET_KEY",
    "role_arn": "YOUR_ROLE_ARN",
}

# Request the Sales Tax Report
reports = Reports(credentials=credentials, marketplace=Marketplaces.US)
report = reports.create_report(
    reportType="GET_FLAT_FILE_SALES_TAX_DATA",
    dataStartTime="2026-01-01T00:00:00Z",
    dataEndTime="2026-03-31T23:59:59Z",
)

# Poll for report completion, then download
report_id = report.payload["reportId"]
# ... poll report status ...
# ... download and parse with pandas ...

# Aggregate by state and jurisdiction
df = pd.read_csv("sales_tax_report.tsv", sep="\t")
state_summary = df.groupby("ship-to-state").agg({
    "marketplace-facilitator-tax": "sum",
    "our-price-tax": "sum",
    "shipping-tax": "sum",
    "gift-wrap-tax": "sum",
}).reset_index()
```

### What Tier 1 Covers

- 100% of Amazon marketplace tax compliance data
- Transaction-level detail for every order
- Jurisdiction-level rate breakdowns (state, county, city, special district)
- Marketplace facilitator vs. seller-collected distinction
- FBA inventory locations for nexus determination
- Settlement reconciliation data

---

## Tier 2: TaxCloud for Filing + Non-Amazon Channels

TaxCloud is a **Certified Service Provider (CSP)** under the Streamlined Sales Tax (SST) agreement. This means the 24 SST member states subsidize TaxCloud's services, making them free for merchants.

### Free Services (SST States)

In the 24 SST member states (AR, GA, IN, IA, KS, KY, MI, MN, NE, NV, NJ, NC, ND, OH, OK, RI, SD, TN, UT, VT, WA, WV, WI, WY):

- **Sales tax registration** -- TaxCloud registers you with the state
- **Tax calculation** -- real-time, address-level rate lookups
- **Return filing** -- TaxCloud prepares and files returns
- **Tax remittance** -- TaxCloud remits collected tax to the state
- **Audit support** -- TaxCloud provides audit defense
- **Exemption certificate processing** -- manages exempt buyers

### Paid Services (Non-SST States)

For the remaining ~21 sales tax states not in SST:

| Service | Cost |
|---|---|
| Filing per state per period | $39-$45 |
| Tax calculation | Included with Premium API plan |

### How TaxCloud Fits the Architecture

1. **Filing automation**: Feed Amazon SP-API data into TaxCloud for return preparation and filing
2. **Non-Amazon tax calculation**: If selling on Shopify, own website, or other channels, TaxCloud provides real-time tax calculation via API
3. **Registration**: TaxCloud handles state registration in SST states
4. **Exemption certificates**: TaxCloud manages exempt buyer documentation

### TaxCloud API Integration

```python
import requests

# TaxCloud Lookup API (for non-Amazon channels)
response = requests.post("https://api.taxcloud.com/1.0/TaxCloud/Lookup", json={
    "apiLoginID": "YOUR_API_LOGIN",
    "apiKey": "YOUR_API_KEY",
    "customerID": "customer_123",
    "cartID": "cart_456",
    "cartItems": [{
        "Index": 0,
        "ItemID": "SKU-001",
        "TIC": "00000",  # Taxability Information Code
        "Price": 29.99,
        "Qty": 1,
    }],
    "origin": {
        "Address1": "123 Main St",
        "City": "Seattle",
        "State": "WA",
        "Zip5": "98101",
    },
    "destination": {
        "Address1": "456 Oak Ave",
        "City": "Los Angeles",
        "State": "CA",
        "Zip5": "90001",
    },
})
```

### Cost Comparison: TaxCloud vs. TaxJar Filing

| Scenario | TaxJar AutoFile | TaxCloud |
|---|---|---|
| Filing in 10 SST states (quarterly) | $45/filing x 40 = $1,800/yr | **$0/yr** |
| Filing in 5 non-SST states (quarterly) | $45/filing x 20 = $900/yr | $45/filing x 20 = $900/yr |
| Filing in 15 states (quarterly) | **$2,700/yr** | **$900/yr** |

---

## Tier 3: Local Reference Database (Optional)

An independent rate database serves as a validation layer, catching discrepancies between what Amazon reports and what should have been collected.

### SalesTaxHandbook Data

- **Cost:** $60/month ($720/year)
- **Coverage:** All US jurisdictions
- **Format:** Downloadable database, updated monthly
- **Use cases:**
  - Cross-check Amazon-reported rates against independent rate data
  - Validate that Amazon applied the correct rate for each jurisdiction
  - Identify rate change discrepancies during transition periods
  - Nexus threshold tracking with independent sales data

### SST Rate & Boundary Files (Free)

- **Cost:** Free
- **Coverage:** 24 SST member states
- **Format:** CSV, updated quarterly
- **URL:** [streamlinedsalestax.org](https://www.streamlinedsalestax.org/Shared-Pages/rate-and-boundary-files)
- **Use cases:**
  - Validate rates in SST states at no cost
  - Map ZIP codes to FIPS jurisdiction codes
  - Build address-to-rate lookup for SST states

### When Tier 3 Is Worth It

| Situation | Recommendation |
|---|---|
| Amazon-only seller, <$1M revenue | Skip Tier 3, trust Amazon's rates |
| Amazon-only seller, >$1M revenue | Use free SST files for spot-checks |
| Multi-channel seller | Consider SalesTaxHandbook for full coverage |
| Audit preparation | Definitely use Tier 3 as independent validation |
| High-volume, high-risk categories | Use Tier 3 (rate errors at scale = material liability) |

---

## System Components to Build

### 1. Amazon Data Ingestion Pipeline

**Purpose:** Fetch, parse, and store all tax-relevant data from Amazon SP-API on a scheduled basis.

**Responsibilities:**
- Authenticate with SP-API using LWA (Login with Amazon) OAuth flow
- Request reports on a configurable schedule (daily, weekly, or on-demand)
- Handle SP-API rate limits and retry logic (exponential backoff)
- Parse TSV report files into structured data
- Store raw reports for audit trail (S3 or local filesystem)
- Store parsed data in SQLite/PostgreSQL for querying
- Track report request status (QUEUED, IN_PROGRESS, DONE, FATAL)

**Key implementation details:**
- Use `python-amazon-sp-api` library for SP-API interaction
- Implement idempotent ingestion (re-running does not create duplicate records)
- Store both raw report files and parsed database records
- Log all API interactions for debugging

```
Schedule: Daily at 2:00 AM UTC
Reports: Sales Tax, Settlements, FBA Inventory
Retention: Raw files kept 7 years (IRS requirement), parsed data indefinitely
```

### 2. Tax Data Aggregation Engine

**Purpose:** Transform raw transaction data into state-by-state, jurisdiction-by-jurisdiction tax summaries aligned with filing periods.

**Responsibilities:**
- Aggregate transactions by state, county, city, and special district
- Group by filing period (monthly, quarterly, annual -- varies by state)
- Separate marketplace facilitator-collected amounts from seller-collected amounts
- Handle refunds and adjustments (apply to the period of the original transaction)
- Calculate net taxable sales, exempt sales, and total tax collected
- Support date range queries for any arbitrary period

**Implementation with pandas:**

```python
import pandas as pd

def aggregate_by_state_and_period(df: pd.DataFrame, period: str = "Q") -> pd.DataFrame:
    """
    Aggregate tax data by state and filing period.
    
    period: 'M' for monthly, 'Q' for quarterly, 'A' for annual
    """
    df["order-date"] = pd.to_datetime(df["order-date"])
    df["period"] = df["order-date"].dt.to_period(period)
    
    return df.groupby(["ship-to-state", "period"]).agg({
        "marketplace-facilitator-tax": "sum",
        "our-price-tax": "sum",
        "shipping-tax": "sum",
        "gift-wrap-tax": "sum",
        "item-price": "sum",       # gross sales
        "item-promotion-discount": "sum",  # discounts
    }).reset_index()
```

### 3. Nexus Threshold Monitor

**Purpose:** Track sales volume and transaction count by state against economic nexus thresholds, alerting when thresholds are approached or crossed.

**Economic nexus thresholds by state (most common):**

| Threshold | States |
|---|---|
| $100,000 revenue OR 200 transactions | Most states (AL, AZ, CO, CT, FL, etc.) |
| $100,000 revenue only (no transaction test) | IN, KS, ME, MS, ND, WA, WI, WY, and others |
| $250,000 revenue | AL (remote seller threshold), OK |
| $500,000 revenue | CA, NY, TX |

**Responsibilities:**
- Maintain a table of current economic nexus thresholds per state
- Calculate trailing 12-month and current-year sales by state
- Compare against thresholds and flag states at 75%, 90%, and 100%
- Track both revenue and transaction count where applicable
- Generate alerts when approaching nexus in a new state
- Distinguish between economic nexus (sales volume) and physical nexus (FBA inventory)

**Alert levels:**
- **Green:** Below 50% of threshold
- **Yellow:** 50-75% of threshold -- start monitoring closely
- **Orange:** 75-90% of threshold -- prepare to register
- **Red:** 90%+ or exceeded -- register and begin filing

### 4. FBA Inventory Nexus Tracker

**Purpose:** Monitor which states hold your FBA inventory, creating physical nexus obligations independent of sales volume.

**Responsibilities:**
- Pull FBA inventory reports from SP-API (`GET_FBA_MYI_ALL_INVENTORY`)
- Map fulfillment center codes to states (e.g., PHX3 = Arizona, BFI4 = Washington)
- Maintain a historical record of which states held inventory and when
- Cross-reference with state registration status
- Alert when inventory appears in a new, unregistered state
- Track inventory duration (some states have de minimis rules)

**Amazon fulfillment center mapping (partial):**

| FC Code Prefix | State | City |
|---|---|---|
| BFI, SEA | WA | Seattle/Kent |
| PHX, TUS | AZ | Phoenix/Tucson |
| ONT, SBD, LAX, LGB | CA | Various |
| MDW, ORD | IL | Chicago area |
| EWR, TEB | NJ | Newark/Teterboro |
| BOS | MA | Boston |
| RIC | VA | Richmond |
| ATL | GA | Atlanta |
| DFW, HOU | TX | Dallas/Houston |
| IND | IN | Indianapolis |

**Note:** Amazon frequently opens new FCs and redistributes inventory. This tracker must be run at least weekly to catch changes.

### 5. Filing Worksheet Generator

**Purpose:** Produce state-by-state filing worksheets that match each state's return format, ready for manual filing or TaxCloud submission.

**Responsibilities:**
- Generate filing data for each registered state and filing period
- Format data to match each state's return line items:
  - Gross sales
  - Exempt sales
  - Taxable sales
  - Tax collected (broken down by jurisdiction if required)
  - Marketplace facilitator amounts (reported separately in many states)
- Export as CSV, PDF, or JSON
- Include supporting schedules (city/county breakdowns where required)
- Flag states where marketplace facilitator amounts = total tax (zero-due returns)

**Output formats:**
- **PDF report:** Human-readable filing worksheet for CPA review or manual filing
- **CSV export:** Machine-readable data for bulk upload to state portals
- **JSON payload:** Structured data for TaxCloud API submission
- **Summary dashboard:** Quick view of all states, amounts, and due dates

### 6. Compliance Calendar

**Purpose:** Track filing deadlines per state based on registration status and assigned filing frequency.

**Responsibilities:**
- Maintain a database of filing frequencies per state (monthly, quarterly, annual)
- Calculate exact due dates accounting for:
  - State-specific rules (e.g., 20th of the month vs. last day)
  - Weekend/holiday adjustments
  - Grace periods where applicable
- Send reminders at configurable intervals (14 days, 7 days, 3 days, 1 day before due)
- Track filing status (not started, in progress, filed, confirmed)
- Handle frequency changes (states may change your frequency based on volume)

**Common filing schedules:**

| Frequency | Typical Due Date | Example States |
|---|---|---|
| Monthly | 20th of following month | CA, TX, NY, FL (high-volume) |
| Quarterly | 20th of month after quarter end | Most states (moderate volume) |
| Annual | January 20 (for prior year) | Low-volume states |
| Semi-annual | Varies | A few states |

### 7. Reconciliation Engine

**Purpose:** Match Amazon-collected tax amounts against filing obligations to prevent double-payment and catch discrepancies.

**Responsibilities:**
- Compare Amazon settlement reports (actual deposits) against sales tax reports (calculated tax)
- Identify discrepancies between:
  - Tax calculated vs. tax collected
  - Tax collected vs. tax remitted by Amazon as marketplace facilitator
  - Tax reported on returns vs. tax actually owed
- Flag transactions where Amazon's marketplace facilitator status is unclear
- Reconcile refunds (ensure refunded tax is accounted for in the correct period)
- Generate discrepancy reports with transaction-level detail

**Common discrepancy scenarios:**
1. Amazon rate differs from state-published rate (usually due to timing of rate changes)
2. Refund processed in a different period than the original sale
3. Product tax code mismatch (item taxed at wrong rate)
4. Shipping taxability difference (some states tax shipping, others do not)
5. Settlement amount does not match sum of individual transaction taxes

### 8. Dashboard / CLI

**Purpose:** Provide visibility into all components through both a command-line interface (for developers/automation) and an optional web dashboard.

**CLI Commands:**

```bash
# Ingest latest data from Amazon
damon-tax ingest --date-range 2026-Q1

# View nexus status across all states
damon-tax nexus --summary

# Generate filing worksheet for a specific state and period
damon-tax filing --state CA --period 2026-Q1

# Run reconciliation
damon-tax reconcile --period 2026-Q1

# Show compliance calendar
damon-tax calendar --upcoming 30

# Export data for TaxCloud submission
damon-tax export --format taxcloud --period 2026-Q1
```

**Dashboard views (if web UI is built):**
- **Home:** Upcoming deadlines, recent alerts, nexus status map
- **Nexus Map:** US map with color-coded nexus status per state
- **Filing Status:** Table of all states, periods, amounts, filing status
- **Reconciliation:** Discrepancy summary with drill-down to transactions
- **Reports:** On-demand report generation and export

---

## Data Flow Diagram

```
+------------------+     +---------------------+     +------------------+
|                  |     |                     |     |                  |
|  Amazon SP-API   |---->|  Data Ingestion     |---->|  SQLite/Postgres |
|                  |     |  Pipeline           |     |  Database        |
|  - Sales Tax Rpt |     |                     |     |                  |
|  - Settlement Rpt|     |  - Fetch reports    |     |  - Transactions  |
|  - FBA Inventory |     |  - Parse TSV/CSV    |     |  - Settlements   |
|  - Financial Evts|     |  - Validate & store |     |  - Inventory     |
|                  |     |                     |     |  - Nexus status  |
+------------------+     +---------------------+     +--------+---------+
                                                              |
                         +------------------------------------+
                         |
              +----------v-----------+
              |                      |
              |  Aggregation Engine  |
              |  (pandas)            |
              |                      |
              |  - By state          |
              |  - By jurisdiction   |
              |  - By period         |
              |  - By channel        |
              +----------+-----------+
                         |
          +--------------+--------------+
          |              |              |
   +------v------+ +----v----+ +-------v--------+
   |             | |         | |                |
   |  Filing     | |  Nexus  | | Reconciliation |
   |  Worksheets | | Monitor | | Engine         |
   |             | |         | |                |
   +------+------+ +----+----+ +-------+--------+
          |              |              |
          +--------------+--------------+
                         |
              +----------v-----------+
              |                      |
              |  Dashboard / CLI     |
              |                      |
              |  - Reports (PDF/CSV) |
              |  - Alerts            |
              |  - Calendar          |
              |  - Nexus map         |
              +----------+-----------+
                         |
              +----------v-----------+
              |                      |
              |  TaxCloud API        |
              |  (Tier 2)            |
              |                      |
              |  - File returns      |
              |  - Non-Amazon calc   |
              |  - Registration      |
              +----------------------+
```

### Data Flow Summary

1. **Ingest:** SP-API reports are fetched daily and parsed into the database
2. **Aggregate:** pandas transforms raw transactions into state/jurisdiction/period summaries
3. **Analyze:** Nexus monitor checks thresholds; reconciliation engine checks consistency
4. **Output:** Filing worksheets generated; alerts raised; dashboard updated
5. **File:** Data exported to TaxCloud for automated filing, or used for manual filing

---

## What's Easy vs. Hard to Replicate from TaxJar

### Easy to Replicate

| TaxJar Feature | Replacement Approach | Effort |
|---|---|---|
| **Transaction import** | SP-API report ingestion | 1-2 weeks |
| **Rate lookups** | Amazon provides rates in reports; TaxCloud API for non-Amazon | 1 week |
| **State-level reporting** | pandas aggregation from SP-API data | 1 week |
| **PDF generation** | Python `reportlab` or `weasyprint` library | 1 week |
| **Dashboard** | CLI first, then optional Flask/Streamlit web UI | 2-3 weeks |
| **Nexus threshold tracking** | Database query against known thresholds | 1 week |

### Medium Difficulty

| TaxJar Feature | Replacement Approach | Effort |
|---|---|---|
| **FBA nexus tracking** | SP-API inventory reports + FC-to-state mapping | 2 weeks |
| **Product taxability** | Only needed for non-Amazon; use TaxCloud TIC codes | 2 weeks |
| **Reconciliation** | Match settlements vs. tax reports; handle edge cases | 3 weeks |
| **Multi-channel aggregation** | Shopify API + Amazon SP-API + normalize schemas | 3-4 weeks |
| **Compliance calendar** | State deadline database + reminder system | 1-2 weeks |

### Hard to Replicate (Use TaxCloud Instead)

| TaxJar Feature | Why It's Hard | Recommended Alternative |
|---|---|---|
| **AutoFile (state portal filing)** | Each state has a different web portal with different forms, logins, and workflows. TaxJar maintains browser automation for 45+ portals. Building and maintaining this is extremely fragile. | Use TaxCloud filing service |
| **Exemption certificate management** | Requires document storage, validation against state rules, buyer communication workflows, and audit-ready retrieval | Use TaxCloud exemption cert processing |
| **Multi-state registration** | Requires knowledge of each state's registration process, forms, and requirements | Use TaxCloud registration (free in SST states) or a registration service |
| **Audit defense** | Requires legal/tax expertise, not just software | Use TaxCloud audit support (free in SST states) or engage a CPA |

---

## Filing Automation Options

### Option 1: TaxCloud Filing (Recommended)

**How it works:** Export filing data from our system in TaxCloud's expected format, submit via API or manual upload. TaxCloud files the return and remits tax.

| Aspect | Detail |
|---|---|
| **Cost** | Free in 24 SST states; $39-$45/state/period for non-SST states |
| **Reliability** | High -- TaxCloud is a CSP with contractual obligations to states |
| **Coverage** | All 45 sales tax states |
| **Effort to integrate** | 2-3 weeks for API integration |
| **Maintenance** | Low -- TaxCloud handles portal changes and form updates |

**Best for:** All sellers. This is the default recommendation.

### Option 2: Manual Filing with Generated Worksheets

**How it works:** Our system generates a filing worksheet for each state/period with all required data pre-calculated. A human logs into each state's portal and enters the numbers.

| Aspect | Detail |
|---|---|
| **Cost** | $0 (your time only) |
| **Time per filing** | 15-30 minutes per state per period |
| **Reliability** | High -- human verification of each filing |
| **Coverage** | All states (you do the work) |
| **Effort to build** | 1-2 weeks for worksheet generator |
| **Maintenance** | Low -- state form changes may require worksheet updates |

**Best for:** Sellers registered in 1-5 states with quarterly filing. At 5 states quarterly, that is 20 filings/year at ~25 min each = ~8 hours/year.

**Not viable for:** Sellers in 15+ states with monthly filing (180 filings/year = 75+ hours/year).

### Option 3: Browser Automation (Not Recommended)

**How it works:** Use Selenium, Playwright, or Skyvern to automate logging into state portals and filing returns.

| Aspect | Detail |
|---|---|
| **Cost** | $0-$100/mo for automation infrastructure |
| **Reliability** | **Low** -- state portals change frequently, CAPTCHAs, MFA |
| **Coverage** | Only states where automation scripts are maintained |
| **Effort to build** | 2-4 weeks per state, ongoing maintenance |
| **Maintenance** | **Very high** -- portals break regularly |

**Why this is not recommended:**
- State portals use CAPTCHAs, multi-factor auth, and session management that break automation
- Portal UI changes break scripts with no notice
- Errors in automated filing can trigger penalties
- The maintenance burden grows linearly with the number of states
- TaxCloud filing is cheaper than the engineering time to maintain automation

**Only consider if:** You have a specific state that TaxCloud does not support and you cannot file manually.

### Option 4: CPA / Tax Service

**How it works:** Provide filing worksheets to a CPA or tax filing service. They handle the actual filing.

| Aspect | Detail |
|---|---|
| **Cost** | $25-$75 per state per filing period |
| **Reliability** | High -- professional responsibility |
| **Coverage** | All states |
| **Effort** | Minimal -- just generate and send worksheets |
| **Maintenance** | None |

**Best for:** Sellers who want professional oversight, are in audit-sensitive categories, or need CPA sign-off for other business reasons.

**Cost comparison at 15 states, quarterly filing (60 filings/year):**

| Method | Annual Cost |
|---|---|
| TaxCloud (10 SST + 5 non-SST) | $0 + $900 = **$900** |
| Manual filing | **$0** (but ~25 hours of labor) |
| CPA at $50/filing | **$3,000** |
| TaxJar AutoFile | **$2,700** (at $45/filing) |

---

## Implementation Roadmap

### Phase 1: Data Foundation (Weeks 1-4)

1. Set up SP-API credentials and authentication
2. Build report ingestion pipeline (Sales Tax, Settlements, FBA Inventory)
3. Design and create SQLite database schema
4. Build basic pandas aggregation by state and period
5. Create CLI for manual report pulling and basic queries

### Phase 2: Analysis & Reporting (Weeks 5-8)

1. Build nexus threshold monitor
2. Build FBA inventory nexus tracker
3. Create filing worksheet generator (CSV + PDF)
4. Build compliance calendar with deadline tracking
5. Build reconciliation engine

### Phase 3: Filing Integration (Weeks 9-12)

1. Integrate with TaxCloud API for automated filing
2. Build multi-channel data ingestion (if needed -- Shopify, etc.)
3. Create web dashboard (optional, Streamlit or Flask)
4. End-to-end testing with real filing data
5. Parallel run alongside current process for one filing period

### Phase 4: Optimization (Ongoing)

1. Automated alerting (email/Slack for nexus changes, upcoming deadlines)
2. Historical trend analysis
3. Audit preparation reports
4. Rate validation against Tier 3 reference data

---

## Technology Stack

| Component | Technology | Rationale |
|---|---|---|
| **Language** | Python 3.11+ | Best SP-API library support, pandas ecosystem |
| **SP-API Client** | `python-amazon-sp-api` | Most maintained Python SP-API wrapper |
| **Data Processing** | pandas | Industry standard for tabular data aggregation |
| **Database** | SQLite (start) -> PostgreSQL (scale) | Zero-config start, easy migration path |
| **PDF Generation** | `weasyprint` or `reportlab` | HTML-to-PDF or programmatic PDF creation |
| **CLI Framework** | `click` or `typer` | Modern Python CLI with type hints |
| **Web Dashboard** | Streamlit (prototype) or Flask (production) | Rapid prototyping vs. full control |
| **Task Scheduling** | `cron` or `APScheduler` | Daily report ingestion, deadline reminders |
| **Configuration** | TOML (`pyproject.toml`) or `.env` | Standard Python project config |

---

## Sources

- [Amazon SP-API Documentation](https://developer-docs.amazon.com/sp-api/)
- [SP-API Reports API Reference](https://developer-docs.amazon.com/sp-api/docs/reports-api-v2021-06-30-reference)
- [python-amazon-sp-api (PyPI)](https://pypi.org/project/python-amazon-sp-api/)
- [TaxCloud CSP Program](https://taxcloud.com/)
- [TaxCloud API Documentation](https://dev.taxcloud.com/)
- [Streamlined Sales Tax Rate & Boundary Files](https://www.streamlinedsalestax.org/Shared-Pages/rate-and-boundary-files)
- [SalesTaxHandbook Rate Data](https://www.salestaxhandbook.com/)
- [Amazon Marketplace Facilitator FAQ](https://sellercentral.amazon.com/gp/help/external/G7VYHGJ8ZT2M58CP)
- [Economic Nexus State-by-State Guide (TaxJar)](https://www.taxjar.com/resources/sales-tax/economic-nexus)
- [Amazon FBA Fulfillment Center Locations](https://www.junglescout.com/blog/amazon-warehouse-locations/)
- Prior research documents in this series (01 through 06)
