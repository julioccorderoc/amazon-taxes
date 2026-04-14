# ROADMAP

**Version:** 1.0
**Last Updated:** 2026-04-13
**Primary Human Owner:** Damon

## Operating Rules for the Planner Agent

1. You may only move one Epic to **Active** at a time.
2. Before marking an Epic **Complete**, you must verify all its Verification Criteria are met in the main branch.
3. Do not parse or extract Epics that depend on incomplete prerequisites.

---

## Epic Ledger

### EPIC-001: MVP CLI — SP-API to Filing Worksheets

- **Status:** Queued
- **Dependencies:** None
- **Business Objective:** Replace TaxJar with a $0/yr CLI that pulls Amazon SP-API tax data and produces filing-ready worksheets for the freelance accountant across all 5 states (WA, NC, GA, OH, MN).
- **Technical Boundary:** `amazon_taxes/` package — `cli.py`, `api.py`, `aggregator.py`, `models.py`, `output.py`. SP-API credential management via `.env` + `python-dotenv`. Data cached as TSV in `data/`. pandas for aggregation. click for CLI. CSV output formatter.
- **Verification Criteria (Definition of Done):**
  - `amazon-taxes report --quarter Q1-2026` produces output with gross sales, marketplace-collected tax, and $0 tax owed per state
  - `amazon-taxes report --quarter Q1-2026 --format csv` writes a CSV matching the PRD schema (`state,period,gross_sales,exempt_sales,taxable_sales,tax_collected_marketplace,tax_owed`)
  - Output numbers match TaxJar's report for the same period
  - SP-API credentials load from `.env` and fail with a clear error message if missing
  - Report data is cached in `data/` and subsequent runs work offline
  - `--state` flag filters to a single state
  - Annual (`--year`) and semi-annual (`--semi-annual`) period flags work for GA and OH respectively

---

### EPIC-002: Polish — UX & Reliability

- **Status:** Queued
- **Dependencies:** EPIC-001
- **Business Objective:** Make the tool pleasant for a non-technical user (Damon) to run day-to-day — rich terminal output, a compliance calendar so deadlines aren't missed, and test coverage to prevent regressions.
- **Technical Boundary:** `output.py` (rich tables), new `calendar` logic in `cli.py` or dedicated module, `tests/` directory mirroring source, `.env.example`, explicit `pull` command in `cli.py`.
- **Verification Criteria (Definition of Done):**
  - `amazon-taxes report` renders a rich terminal table matching the PRD mockup
  - `amazon-taxes calendar` shows upcoming filing deadlines for the next 90 days with state, due date, and frequency
  - `amazon-taxes pull --quarter Q1-2026` explicitly fetches data; `--force` re-downloads even if cached
  - `.env.example` documents all required SP-API environment variables
  - Missing credentials, missing data, and SP-API errors produce user-friendly messages (no tracebacks)
  - `uv run pytest` passes with tests covering aggregation logic, output formatting, and CLI argument parsing
  - Report generation from cached data completes in <1 second

---

### EPIC-003: Agent Skill & Setup Wizard

- **Status:** Queued
- **Dependencies:** EPIC-002
- **Business Objective:** Make amazon-taxes invocable as a Claude Code agent skill so tax questions can be answered conversationally, and add a setup wizard so Damon can configure credentials without editing files by hand.
- **Technical Boundary:** `SKILL.md` at project root, `amazon-taxes setup` command in `cli.py`, potential multi-channel data stubs (eBay/Walmart — stretch).
- **Verification Criteria (Definition of Done):**
  - `SKILL.md` exists with valid frontmatter and instructs an agent to run `report`, `calendar`, and `pull` commands
  - A Claude Code agent can invoke the skill and return filing data in a conversational answer
  - `amazon-taxes setup` interactively prompts for SP-API credentials and writes `.env`
  - Setup wizard validates credentials by making a test SP-API call

---

### EPIC-004: Future Expansion

- **Status:** Backlog
- **Dependencies:** EPIC-003
- **Business Objective:** Extend coverage beyond Amazon-only data if NCL's multi-channel volume or filing obligations grow.
- **Technical Boundary:** eBay/Walmart/TikTok marketplace API integrations, Shopify tax collection, nexus monitoring, TaxCloud auto-filing.
- **Verification Criteria (Definition of Done):**
  - At least one additional marketplace data source is integrated and aggregated alongside Amazon data
  - Compliance calendar reflects any new filing obligations triggered by nexus changes
