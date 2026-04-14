# amazon-taxes

Amazon tax reports for $0-return state filings.

## Why

NCL pays TaxJar $1,128/year (rising to $1,599) for what amounts to a report viewer. All our sales are through marketplaces (Amazon, eBay, Walmart, TikTok) that collect and remit sales tax as marketplace facilitators. All 5 state filings are $0 returns. This tool pulls the same data directly from Amazon's SP-API — for free.

## Filing States

| State | Frequency | Due Dates |
|---|---|---|
| Washington (WA) | Quarterly | Jan 25, Apr 25, Jul 25, Oct 25 |
| North Carolina (NC) | Quarterly | Jan 20, Apr 20, Jul 20, Oct 20 |
| Georgia (GA) | Annual | Jan 20 |
| Ohio (OH) | Semi-Annual | Jul 23, Jan 23 |
| Minnesota (MN) | Annual | Feb 5 |

## Quick Start

```bash
# Install dependencies
uv sync

# Configure SP-API credentials
cp .env.example .env
# Edit .env with your Amazon SP-API credentials

# Pull tax data for Q1 2026
uv run amazon-taxes pull --quarter Q1-2026

# Generate filing reports
uv run amazon-taxes report --quarter Q1-2026

# Single state
uv run amazon-taxes report --quarter Q1-2026 --state WA

# Export as CSV
uv run amazon-taxes report --quarter Q1-2026 --format csv --output reports/wa-q1.csv

# Check upcoming filing deadlines
uv run amazon-taxes calendar
```

## Output

Terminal table showing gross sales, marketplace-collected tax, and tax owed ($0) per state. Export to CSV for the freelance accountant to use when filing on state portals.

## Documentation

- [Product Requirements](docs/PRD.md)
- [Implementation Roadmap](docs/roadmap.md)
- [Research (TaxJar analysis, SP-API, tax complexity)](docs/research/README.md)
