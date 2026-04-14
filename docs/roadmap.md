# ROADMAP

**Version:** 2.0
**Last Updated:** 2026-04-14
**Primary Human Owner:** Damon

## Operating Rules for the Planner Agent

1. You may only move one Epic to **Active** at a time.
2. Before marking an Epic **Complete**, you must verify all its Verification Criteria are met in the main branch.
3. Do not parse or extract Epics that depend on incomplete prerequisites.

---

## Epic Ledger

### EPIC-001: MVP CLI — SP-API to Filing Worksheets

- **Status:** Complete (Deprecated)
- **Dependencies:** None
- **Note:** MVP was built with hardcoded NCL-specific logic (5 states, $0-return language, calendar command). Superseded by the generic architecture in EPIC-005/006.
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

- **Status:** Deprecated
- **Dependencies:** EPIC-001
- **Note:** Scope absorbed into EPIC-005 (generic pipeline includes rich output, error handling, tests). Calendar command removed from generic architecture.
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

- **Status:** Deprecated
- **Dependencies:** EPIC-002
- **Note:** Scope absorbed into EPIC-006 (generic shareable skill). Setup wizard deferred.
- **Business Objective:** Make amazon-taxes invocable as a Claude Code agent skill so tax questions can be answered conversationally, and add a setup wizard so Damon can configure credentials without editing files by hand.
- **Technical Boundary:** `SKILL.md` at project root, `amazon-taxes setup` command in `cli.py`, potential multi-channel data stubs (eBay/Walmart — stretch).
- **Verification Criteria (Definition of Done):**
  - `SKILL.md` exists with valid frontmatter and instructs an agent to run `report`, `calendar`, and `pull` commands
  - A Claude Code agent can invoke the skill and return filing data in a conversational answer
  - `amazon-taxes setup` interactively prompts for SP-API credentials and writes `.env`
  - Setup wizard validates credentials by making a test SP-API call

---

### EPIC-004: Future Expansion

- **Status:** Deprecated
- **Dependencies:** EPIC-003
- **Note:** Multi-marketplace integration deferred indefinitely. May revisit if filing obligations expand beyond Amazon.
- **Business Objective:** Extend coverage beyond Amazon-only data if NCL's multi-channel volume or filing obligations grow.
- **Technical Boundary:** eBay/Walmart/TikTok marketplace API integrations, Shopify tax collection, nexus monitoring, TaxCloud auto-filing.
- **Verification Criteria (Definition of Done):**
  - At least one additional marketplace data source is integrated and aggregated alongside Amazon data
  - Compliance calendar reflects any new filing obligations triggered by nexus changes

---

### EPIC-005: Generic Data Pipeline

- **Status:** Active
- **Dependencies:** None (clean-slate refactor)
- **Business Objective:** Refactor the CLI into a generic, shareable Amazon sales tax report processor. Flag-driven state selection, dual data source support (manual CSV import + SP-API), normalized internal schema, no hardcoded business logic.
- **Technical Boundary:** `amazon_taxes/` package — `cli.py` (import/pull/report commands), `loaders.py` (CSV/TSV normalization), `api.py` (SP-API fetch), `aggregator.py` (pandas aggregation), `models.py` (period/schema dataclasses), `output.py` (rich table, CSV). `--states` flag required on `report` command. Calendar command removed.
- **Verification Criteria (Definition of Done):**
  - `amazon-taxes import <file.csv> --quarter Q1-2026` loads a Seller Central CSV and caches normalized data
  - `amazon-taxes pull --quarter Q1-2026` fetches via SP-API and caches normalized data
  - `amazon-taxes report --states WA,NC --quarter Q1-2026` generates per-state summaries for user-specified states only
  - `--states` is required — no default state list
  - All four period flags work: `--quarter`, `--month`, `--year`, `--semi-annual`
  - `--format csv` and `--output <file>` work for all period/state combinations
  - Manual CSV import path works without any `.env` credentials
  - `uv run pytest` passes with tests covering import, aggregation, output, and CLI parsing

---

### EPIC-006: Shareable Agent Skill

- **Status:** Active
- **Dependencies:** EPIC-005
- **Business Objective:** Package the tool as a generic Claude Code agent skill that any Amazon seller can use. SKILL.md describes capabilities without embedding business-specific rules (states, deadlines, frequencies). Updated builder docs (CLAUDE.md, README.md, roadmap) separate tool documentation from project development context.
- **Technical Boundary:** `SKILL.md` (generic skill definition), `CLAUDE.md` (builder instructions), `README.md` (generic tool README), `docs/roadmap.md` (updated epic ledger).
- **Verification Criteria (Definition of Done):**
  - `SKILL.md` contains zero references to specific states, deadlines, dollar amounts, or company names
  - `SKILL.md` documents both data source paths (manual CSV, SP-API) and all CLI flags
  - `CLAUDE.md` reflects generic architecture (loaders.py, no calendar, --states flag)
  - `README.md` is usable by any Amazon seller without NCL-specific context
  - `docs/roadmap.md` deprecates old epics and tracks 005/006
