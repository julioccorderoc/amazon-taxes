# amazon-taxes: Product Requirements Document

## Problem Statement

- NCL pays TaxJar $1,128/yr (Basic 5K plan $528 + $600 flex fees), rising to $1,599/yr in October 2026
- TaxJar is used ONLY as a report viewer -- AutoFile is unused (0 credits used)
- Only Amazon is connected to TaxJar (despite selling on multiple channels)
- All 5 filing states are $0 returns -- Amazon and other marketplaces (eBay, Walmart, TikTok) collect and remit sales tax as marketplace facilitators
- Boss uses TaxJar "simply to calculate the info needed to file state taxes"
- Boss's verdict: "the cost does not justify the info we're getting"
- A Python CLI pulling the same data from Amazon SP-API replaces TaxJar at $0 additional cost (SP-API access is already paid for)

## User Personas

### Damon (Boss)

- Non-technical. Runs the command, reviews output, hands to freelancer
- Needs: one command, clear output, no fuss
- Current workflow: opens TaxJar, looks at state-by-state numbers, gives them to freelancer

### Freelance Accountant

- Receives data from Damon, enters numbers into state tax portals
- Needs: filing-ready data matching state form fields (gross sales, marketplace-collected tax, tax owed = $0)
- Prefers CSV or printable format

## Scope

### In scope (MVP)

- Pull Amazon SP-API tax data
- Aggregate by the 5 filing states
- Generate filing worksheets (terminal table + CSV)
- CLI interface
- Cached report downloads in `data/`

### Out of scope (for now)

- TaxCloud integration (all filings are $0, no need)
- Auto-filing to state portals
- Nexus monitoring
- Multi-channel data ingestion (eBay/Walmart/TikTok)
- Web dashboard
- Database

## Filing States & Schedule

| State | Frequency | Due Dates | Notes |
|---|---|---|---|
| Washington (WA) | Quarterly | Jan 25, Apr 25, Jul 25, Oct 25 | Destination-based |
| North Carolina (NC) | Quarterly | Jan 20, Apr 20, Jul 20, Oct 20 | Destination-based |
| Georgia (GA) | Annual | Jan 20 | Destination-based |
| Ohio (OH) | Semi-Annual | Jul 23, Jan 23 | Origin-based (hybrid) |
| Minnesota (MN) | Annual | Feb 5 | Destination-based |

All 5 states are SST (Streamlined Sales Tax) member states.

## CLI Interface

```text
# Generate filing reports
amazon-taxes report --quarter Q1-2026              # all 5 states
amazon-taxes report --quarter Q1-2026 --state WA   # single state
amazon-taxes report --year 2025 --state GA          # annual filer
amazon-taxes report --semi-annual H1-2026 --state OH  # semi-annual
amazon-taxes report --quarter Q1-2026 --format csv  # CSV output
amazon-taxes report --quarter Q1-2026 --output wa-q1.csv  # save to file

# Compliance calendar
amazon-taxes calendar                               # next 90 days
amazon-taxes calendar --days 180                    # next 180 days

# Data management
amazon-taxes pull --quarter Q1-2026                 # fetch from SP-API
amazon-taxes pull --quarter Q1-2026 --force         # re-download
```

The pyproject.toml entry point:

```toml
[project.scripts]
amazon-taxes = "amazon_taxes.cli:app"
```

## Agent Skill Interface

amazon-taxes is designed to be invocable as a Claude Code agent skill via a SKILL.md file. The skill tells an AI agent how to:

- Run `amazon-taxes report` to generate filing worksheets
- Run `amazon-taxes calendar` to check upcoming deadlines
- Run `amazon-taxes pull` to fetch fresh data
- Interpret the output and answer questions about tax data

The SKILL.md file will be created in Phase 3 after the CLI is functional.

Example skill frontmatter:

```yaml
---
name: amazon-taxes
description: Generate Amazon sales tax filing reports for NCL's 5 state $0-return filings. Use when asked about tax reports, filing deadlines, or sales tax data.
---
```

## Output Format

### Terminal Table (default)

```text
┌─────────────────────────────────────────────────────┐
│ amazon-taxes — Q1 2026 Filing Report                 │
├───────────┬──────────────┬───────────────┬──────────┤
│ State     │ Gross Sales  │ Tax Collected │ Tax Owed │
│           │              │ (Marketplace) │          │
├───────────┼──────────────┼───────────────┼──────────┤
│ WA        │ $42,318.50   │ $4,231.85     │ $0.00    │
│ NC        │ $18,927.00   │ $1,324.89     │ $0.00    │
├───────────┼──────────────┼───────────────┼──────────┤
│ TOTAL     │ $61,245.50   │ $5,556.74     │ $0.00    │
└───────────┴──────────────┴───────────────┴──────────┘
All tax collected and remitted by Amazon as marketplace facilitator.
```

### CSV Export

```csv
state,period,gross_sales,exempt_sales,taxable_sales,tax_collected_marketplace,tax_owed
WA,Q1-2026,42318.50,0.00,42318.50,4231.85,0.00
NC,Q1-2026,18927.00,0.00,18927.00,1324.89,0.00
```

## Data Source

**Primary:** Amazon SP-API report `GET_FLAT_FILE_SALES_TAX_DATA`

- 48 columns including: order date, ship-to state, item price, tax amounts, tax collection model, responsible party, marketplace facilitator tax
- Key columns for our use: `ship-to-state`, `total-tax`, `total-tax-collected-by-amazon`, `item-price`, `shipping-price`, `order-date`
- Reports are TSV format, requested via SP-API Reports endpoint

**Fallback:** If `GET_FLAT_FILE_SALES_TAX_DATA` is unavailable, use `GET_FLAT_FILE_ORDER_REPORT_DATA_TAX` or Orders API + Finances API.

**Credentials** (environment variables):

- `SP_API_REFRESH_TOKEN`
- `SP_API_LWA_APP_ID`
- `SP_API_LWA_CLIENT_SECRET`
- `SP_API_AWS_ACCESS_KEY`
- `SP_API_AWS_SECRET_KEY`
- `SP_API_ROLE_ARN`
- `SP_API_MARKETPLACE_ID` (default: ATVPDKIKX0DER for US)

## Technical Architecture

```text
Amazon SP-API
    │
    ▼
┌──────────┐    ┌──────────────┐    ┌──────────────┐
│  api.py  │───▶│ data/*.tsv   │───▶│ aggregator.py│
│ (fetch)  │    │ (cached)     │    │ (pandas)     │
└──────────┘    └──────────────┘    └──────┬───────┘
                                          │
                                    ┌─────▼──────┐
                                    │ output.py  │
                                    │ (rich/csv) │
                                    └─────┬──────┘
                                          │
                                    ┌─────▼──────┐
                                    │  cli.py    │
                                    │ (click)    │
                                    └────────────┘
```

**Key design decisions:**

- No database -- pandas processes TSV files directly
- Reports cached in `data/` directory (gitignored) to avoid re-fetching
- Filing states and schedules hardcoded in `models.py` (5 states, changes rarely)
- SP-API reports are async (request -> poll -> download); `pull` command handles this

## Non-Functional Requirements

- **Platform:** macOS (boss's machine)
- **Runtime:** Python 3.13, managed via uv
- **Dependencies:** click/typer, pandas, rich, python-amazon-sp-api, python-dotenv
- **Offline capable:** once data is pulled, reports work without internet
- **Performance:** report generation should be instant from cached data (<1 second)
- **Error handling:** clear messages for missing credentials, missing data, API errors

## Success Criteria

1. `amazon-taxes report --quarter Q1-2026` produces output matching TaxJar's numbers for the same period
2. Freelance accountant confirms the CSV has what they need for state portal entry
3. Boss can run the tool without assistance after initial setup
4. TaxJar subscription is cancelled

## Risks & Mitigations

| Risk | Mitigation |
|---|---|
| SP-API report unavailable or different format | Test early; have fallback to Orders API |
| Boss can't run CLI | Add `amazon-taxes setup` wizard; provide .env.example |
| State filing requirements change | Only 5 states, all $0 -- changes are rare and low-impact |
| SP-API credentials expire | Document renewal process in README |

## Future Considerations (Post-MVP)

- **Phase 2:** Rich terminal output, compliance calendar, better error handling, tests
- **Phase 3:** SKILL.md agent skill file, `amazon-taxes setup` wizard, eBay/Walmart data integration
- **Phase 4:** Shopify tax collection (if volume grows), nexus monitoring, TaxCloud auto-filing
