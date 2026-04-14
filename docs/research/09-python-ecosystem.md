# Python Ecosystem for Tax Automation

> A practical catalog of Python libraries and tools relevant to building a TaxJar replacement. Covers Amazon SP-API integration, tax rate lookups, data processing, PDF generation, web frameworks, databases, scheduling, and CLI tooling.

## Amazon SP-API Integration

### Primary: python-amazon-sp-api (by saleweaver)

The most popular and well-maintained community library for Amazon's Selling Partner API.

- **PyPI:** `pip install python-amazon-sp-api`
- **Repository:** [github.com/saleweaver/python-amazon-sp-api](https://github.com/saleweaver/python-amazon-sp-api)
- **Documentation:** [python-amazon-sp-api.readthedocs.io](https://python-amazon-sp-api.readthedocs.io/)
- **License:** MIT
- **Supports:** Orders, Reports, Finances, Feeds, Catalog Items, FBA Inventory, Notifications, and all other SP-API endpoints
- **Key features:**
  - httpx-based transport with connection pooling
  - Async support (`from sp_api.api import AsyncOrders`)
  - Built-in rate limiting and retry logic
  - Automatic credential refresh
  - Handles Restricted Data Token (RDT) requests transparently

#### Example: Requesting Tax Reports and Order Data

```python
from sp_api.api import ReportsV2, Orders, Finances
from sp_api.base.reportTypes import ReportType

# Request the flat file sales tax report
reports = ReportsV2()
res = reports.create_report(
    reportType=ReportType.GET_FLAT_FILE_SALES_TAX_DATA,
    dataStartTime="2026-01-01T00:00:00Z",
    dataEndTime="2026-03-31T23:59:59Z",
)
report_id = res.payload["reportId"]

# Check report status and download when ready
status = reports.get_report(report_id)
if status.payload["processingStatus"] == "DONE":
    doc_id = status.payload["reportDocumentId"]
    document = reports.get_report_document(doc_id)
    # document.payload contains the URL and optional decryption details

# Get orders with tax info
orders = Orders()
result = orders.get_orders(CreatedAfter="2026-01-01")
for order in result.payload["Orders"]:
    order_id = order["AmazonOrderId"]
    items = orders.get_order_items(order_id)
    # Each item includes ItemTax, ItemPrice, etc.

# Financial events with tax breakdown
finances = Finances()
result = finances.list_financial_events(PostedAfter="2026-01-01")
for event in result.payload.get("ShipmentEventList", []):
    for item in event.get("ShipmentItemList", []):
        tax_collected = item.get("ItemTaxWithheldList", [])
```

### Required SP-API Credentials

| Credential | Source | Notes |
|---|---|---|
| `refresh_token` | Seller Central app authorization | Obtained when seller authorizes your app |
| `lwa_app_id` | Login with Amazon (LWA) developer console | Client ID for OAuth |
| `lwa_client_secret` | Login with Amazon (LWA) developer console | Client secret for OAuth |
| `aws_access_key` | AWS IAM console | For the IAM user linked to SP-API |
| `aws_secret_key` | AWS IAM console | For the IAM user linked to SP-API |
| `role_arn` | AWS IAM console | IAM role ARN that grants SP-API access |

Credentials can be stored in environment variables, a `.env` file, or passed via a `credentials` dict. The library reads `SP_API_*` env vars by default.

### Important SP-API Caveats

- **Tax report availability:** `GET_FLAT_FILE_SALES_TAX_DATA` may require enabling the Tax Document Library in Seller Central. Some sellers only have access to `GET_MARKETPLACE_TAX_VALUES` or `GET_FLAT_FILE_ORDER_REPORT_DATA_TAX` depending on account type.
- **Restricted Data Token (RDT):** Tax reports and buyer PII require RDT authorization. The library handles this, but the app must declare restricted data elements during app registration.
- **SP-API costs (as of 2026):** Developer registration is $1,400/year + potential usage-based fees. Basic tier includes 2.5M GET calls/month, 500K POST calls/month.
- **Rate limits:** Each API section has its own burst and sustained rate limits (e.g., Orders: 1 request/second sustained, 20 burst). The library queues and retries automatically.
- **Report processing time:** Tax reports can take 5-30 minutes to generate. Implement a polling or webhook-based flow.
- **Marketplace-specific:** Each marketplace (US, CA, MX, etc.) requires separate API calls. Use `marketplace=Marketplaces.US` to scope requests.

---

## Tax Rate Lookup Libraries

### taxjar-python (Official TaxJar Client)

- **PyPI:** `pip install taxjar`
- **Repository:** [github.com/taxjar/taxjar-python](https://github.com/taxjar/taxjar-python)
- **Use case:** If continuing to use TaxJar's API for rate lookups or as a reference implementation
- **Note:** Requires active TaxJar subscription; Stripe acquisition may affect long-term availability

```python
import taxjar

client = taxjar.Client(api_key="YOUR_API_KEY")
rates = client.rates_for_location("90210", {"city": "Beverly Hills", "state": "CA"})
print(rates.combined_rate)  # e.g., 0.1025
```

### zip.tax API (Direct HTTP)

- **Website:** [zip.tax](https://zip.tax/)
- **Code samples:** [github.com/ZipTax/sales-tax-code-samples](https://github.com/ZipTax/sales-tax-code-samples)
- **Free tier:** 100 calls/month (no credit card required)
- **Paid tiers:** Growth $29/mo, Pro $39/mo
- **Coverage:** Address-level US rates with city, county, state, and special district breakdown

```python
import httpx

response = httpx.get(
    "https://api.zip-tax.com/request/v40",
    params={"key": "YOUR_KEY", "postalcode": "90210"}
)
data = response.json()["results"][0]
print(data["taxSales"])  # Combined sales tax rate
```

### No Significant Open-Source Tax Calculation Library

As documented in [05-tax-rate-data-sources.md](./05-tax-rate-data-sources.md), there is no mature, production-ready open-source US sales tax engine in Python (or any language). The closest options are wrappers around commercial APIs or prototype-quality repos with minimal maintenance.

---

## Data Processing

### pandas

The essential library for aggregating and analyzing Amazon report data.

- **PyPI:** `pip install pandas`
- **Documentation:** [pandas.pydata.org](https://pandas.pydata.org/docs/)
- **Use cases:**
  - Reading Amazon CSV/TSV reports into DataFrames
  - Pivoting sales data by state, jurisdiction, tax category
  - Calculating nexus thresholds (rolling 12-month revenue by state)
  - Merging order data with tax rate data
  - Time-series analysis of tax collection trends

```python
import pandas as pd

# Read Amazon flat file report (tab-separated)
df = pd.read_csv("sales_tax_report.tsv", sep="\t")

# Aggregate tax by state
state_tax = df.groupby("state").agg(
    total_sales=("item-price", "sum"),
    total_tax=("item-tax", "sum"),
    order_count=("order-id", "nunique"),
).reset_index()

# Check nexus thresholds
nexus_check = state_tax[
    (state_tax["total_sales"] > 100_000) | (state_tax["order_count"] > 200)
]
```

### polars

A faster alternative to pandas for larger datasets, written in Rust.

- **PyPI:** `pip install polars`
- **Documentation:** [docs.pola.rs](https://docs.pola.rs/)
- **When to use:** If Amazon report data exceeds what pandas handles comfortably (millions of rows), or for faster batch processing
- **Key advantage:** 5-10x faster than pandas for aggregation, lazy evaluation, lower memory footprint

```python
import polars as pl

df = pl.read_csv("sales_tax_report.tsv", separator="\t")
state_tax = df.group_by("state").agg(
    pl.col("item-price").sum().alias("total_sales"),
    pl.col("item-tax").sum().alias("total_tax"),
    pl.col("order-id").n_unique().alias("order_count"),
)
```

### openpyxl

For reading and writing Amazon's Excel-format reports.

- **PyPI:** `pip install openpyxl`
- **Documentation:** [openpyxl.readthedocs.io](https://openpyxl.readthedocs.io/)
- **Use case:** Some Amazon reports download as `.xlsx`; openpyxl is the engine pandas uses for Excel I/O
- **Note:** Install alongside pandas for `pd.read_excel()` support

### csv (Standard Library)

- **Documentation:** [docs.python.org/3/library/csv.html](https://docs.python.org/3/library/csv.html)
- **Use cases:**
  - Parsing SST boundary/rate files (comma-delimited, no headers)
  - Reading SalesTaxHandbook data exports
  - Writing processed data for import into other systems
- **Advantage:** Zero dependencies, always available

---

## PDF Generation for Filing Reports

### ReportLab

The gold standard for programmatic, data-driven PDF creation in Python.

- **PyPI:** `pip install reportlab`
- **Documentation:** [docs.reportlab.com](https://docs.reportlab.com/)
- **License:** BSD (open source core); commercial add-ons available
- **Strengths:**
  - Pixel-precise layout control
  - Complex tables with spanning cells, alternating row colors
  - Charts and graphs (bar, pie, line)
  - Template-based page layouts (headers, footers, page numbers)
  - Production-proven (used by Wikipedia, NASA)
- **Best for:** Tax filing summaries, jurisdiction-detail reports, formal documents

```python
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet

doc = SimpleDocTemplate("tax_report_Q1_2026.pdf", pagesize=letter)
styles = getSampleStyleSheet()

data = [
    ["State", "Taxable Sales", "Tax Collected", "Tax Due"],
    ["CA", "$150,000", "$14,625", "$14,625"],
    ["TX", "$85,000", "$6,631", "$6,631"],
]

table = Table(data)
table.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), colors.grey),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
    ("GRID", (0, 0), (-1, -1), 1, colors.black),
]))

doc.build([Paragraph("Q1 2026 Tax Summary", styles["Title"]), table])
```

### FPDF2

A lightweight, dependency-free PDF library. Fork/successor of the original PyFPDF.

- **PyPI:** `pip install fpdf2`
- **Documentation:** [py-pdf.github.io/fpdf2/](https://py-pdf.github.io/fpdf2/)
- **License:** LGPL-3.0
- **Strengths:**
  - Minimal dependencies (pure Python)
  - Simple API for straightforward documents
  - Good for invoices and simple tabular reports
- **Limitation:** Less control over complex layouts than ReportLab

### WeasyPrint

HTML/CSS to PDF rendering. Design reports as HTML templates, render to production-quality PDF.

- **PyPI:** `pip install weasyprint`
- **Documentation:** [doc.courtbouillon.org/weasyprint/](https://doc.courtbouillon.org/weasyprint/)
- **License:** BSD
- **Strengths:**
  - Design PDFs using familiar HTML/CSS (including Flexbox, Grid)
  - Use Jinja2 templates for dynamic data injection
  - CSS `@page` rules for headers, footers, margins
  - Supports web fonts and modern CSS
- **Limitation:** Requires system-level dependencies (Pango, GDK-Pixbuf); heavier install

```python
from weasyprint import HTML
from jinja2 import Template

html_template = Template("""
<html>
<head><style>
  table { border-collapse: collapse; width: 100%; }
  th, td { border: 1px solid #333; padding: 8px; text-align: right; }
  th { background: #2c3e50; color: white; }
</style></head>
<body>
  <h1>Q1 2026 Sales Tax Report</h1>
  <table>
    <tr><th>State</th><th>Sales</th><th>Tax</th></tr>
    {% for row in data %}
    <tr><td>{{ row.state }}</td><td>{{ row.sales }}</td><td>{{ row.tax }}</td></tr>
    {% endfor %}
  </table>
</body>
</html>
""")

html = html_template.render(data=[
    {"state": "CA", "sales": "$150,000", "tax": "$14,625"},
    {"state": "TX", "sales": "$85,000", "tax": "$6,631"},
])
HTML(string=html).write_pdf("tax_report.pdf")
```

### Recommendation

- **WeasyPrint** for filing reports where design flexibility matters (HTML/CSS templating is faster to iterate on)
- **ReportLab** for maximum programmatic control, complex layouts, or when system dependencies are a concern
- **FPDF2** for quick, simple documents with minimal overhead

---

## Web Framework (for Dashboard / Internal API)

### FastAPI

Modern, async Python web framework with automatic API documentation.

- **PyPI:** `pip install fastapi uvicorn`
- **Documentation:** [fastapi.tiangolo.com](https://fastapi.tiangolo.com/)
- **License:** MIT
- **Strengths:**
  - Automatic OpenAPI/Swagger docs at `/docs`
  - Pydantic-based request/response validation
  - Async support (important for concurrent SP-API calls)
  - Dependency injection system
  - Excellent for building internal REST APIs
- **Best for:** Backend API that the dashboard frontend consumes; webhook endpoints for Amazon notifications

```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Damon Tax Service")

class NexusStatus(BaseModel):
    state: str
    revenue: float
    threshold: float
    exceeded: bool

@app.get("/api/nexus/{state}", response_model=NexusStatus)
async def check_nexus(state: str):
    # Query database for state revenue
    ...
```

### Streamlit

Rapid data dashboard creation without frontend code.

- **PyPI:** `pip install streamlit`
- **Documentation:** [docs.streamlit.io](https://docs.streamlit.io/)
- **License:** Apache-2.0
- **Strengths:**
  - Build interactive dashboards in pure Python
  - Native DataFrame display, charts, tables
  - File upload/download widgets
  - No HTML/CSS/JS required
  - Hot reload during development
- **Best for:** Internal nexus monitoring dashboard, tax liability visualizations, ad-hoc reporting

```python
import streamlit as st
import pandas as pd

st.title("Nexus Monitoring Dashboard")

df = pd.read_csv("nexus_status.csv")
st.dataframe(df.style.highlight_max(axis=0))

state = st.selectbox("Select State", df["state"].unique())
st.metric("Revenue", f"${df[df.state == state].revenue.iloc[0]:,.2f}")
st.metric("Threshold", f"${df[df.state == state].threshold.iloc[0]:,.2f}")
```

### Flask

Lightweight, well-established web framework.

- **PyPI:** `pip install flask`
- **Documentation:** [flask.palletsprojects.com](https://flask.palletsprojects.com/)
- **License:** BSD-3-Clause
- **Strengths:** Minimal, huge ecosystem of extensions, well-documented
- **Best for:** Simple admin interfaces, if the team is already familiar with Flask
- **Note:** No native async support (use Quart if async is needed)

### Recommendation

- **FastAPI** as the primary backend (API endpoints, webhook handlers, async SP-API calls)
- **Streamlit** for quick internal dashboards and data exploration
- Flask only if the team has strong existing preference/experience

---

## Database

### SQLite

- **Documentation:** [docs.python.org/3/library/sqlite3.html](https://docs.python.org/3/library/sqlite3.html)
- **Strengths:**
  - Zero configuration, no server process
  - Built into Python standard library
  - Single-file database, easy to back up
  - Handles millions of rows with proper indexing
- **Best for:** Early development, single-user CLI tools, small-to-medium datasets
- **Limitation:** Single-writer concurrency; not ideal if multiple processes write simultaneously

### PostgreSQL

- **Python driver:** `pip install psycopg` (psycopg 3) or `pip install psycopg2-binary` (legacy)
- **Documentation:** [www.psycopg.org/psycopg3/docs/](https://www.psycopg.org/psycopg3/docs/)
- **Strengths:**
  - Full ACID compliance with concurrent access
  - JSON/JSONB columns for semi-structured Amazon data
  - Excellent indexing (B-tree, GIN, GiST)
  - Extensions: PostGIS for geographic tax jurisdiction queries
- **Best for:** Production deployment, multi-user dashboard, if data volume or concurrency grows

### SQLAlchemy

- **PyPI:** `pip install sqlalchemy`
- **Documentation:** [docs.sqlalchemy.org](https://docs.sqlalchemy.org/)
- **License:** MIT
- **Use case:** ORM layer that works with both SQLite and PostgreSQL. Define models once, switch backends via connection string.
- **Recommendation:** Use SQLAlchemy Core (not ORM) for data-heavy workloads; use ORM for web app models.

```python
from sqlalchemy import create_engine, MetaData, Table, Column, Integer, String, Float, Date

engine = create_engine("sqlite:///amazon_taxes.db")  # Swap to PostgreSQL later
metadata = MetaData()

orders = Table("orders", metadata,
    Column("id", Integer, primary_key=True),
    Column("amazon_order_id", String, unique=True),
    Column("state", String(2)),
    Column("total_price", Float),
    Column("tax_collected", Float),
    Column("order_date", Date),
)
metadata.create_all(engine)
```

### Recommendation

Start with **SQLite** for development and initial deployment. Migrate to **PostgreSQL** if/when concurrent access or scale demands it. Use **SQLAlchemy** from the start to make the migration painless.

---

## Task Scheduling

### APScheduler

Cron-like in-process scheduling for Python applications.

- **PyPI:** `pip install apscheduler`
- **Documentation:** [apscheduler.readthedocs.io](https://apscheduler.readthedocs.io/)
- **License:** MIT
- **Strengths:**
  - Cron, interval, and date-based triggers
  - Persistent job stores (SQLAlchemy, MongoDB, Redis)
  - Works inside FastAPI/Flask applications
- **Best for:** Periodic report fetching, daily nexus threshold checks, scheduled data syncs

```python
from apscheduler.schedulers.asyncio import AsyncIOScheduler

scheduler = AsyncIOScheduler()

@scheduler.scheduled_job("cron", hour=6, minute=0)
async def daily_tax_report_pull():
    """Pull yesterday's Amazon tax data every morning at 6 AM."""
    ...

@scheduler.scheduled_job("cron", day=1, hour=8)
async def monthly_nexus_check():
    """Check nexus thresholds on the 1st of each month."""
    ...

scheduler.start()
```

### Celery

Distributed task queue for complex job processing.

- **PyPI:** `pip install celery`
- **Documentation:** [docs.celeryq.dev](https://docs.celeryq.dev/)
- **License:** BSD-3-Clause
- **Strengths:** Distributed workers, retry logic, result backends, monitoring (Flower)
- **Best for:** If workload grows to need distributed processing or complex task dependencies
- **Caveat:** Requires a message broker (Redis or RabbitMQ); overkill for a small system

### System cron

- **Use case:** Simplest option for periodic script execution (e.g., `crontab -e` to schedule a Python script)
- **Best for:** Running standalone CLI commands on a fixed schedule without an always-on Python process
- **Limitation:** No built-in retry, monitoring, or dependency management

### Recommendation

Start with **APScheduler** (integrates directly into the FastAPI app). Move to **Celery** only if task volume or distribution demands it. Use **system cron** for one-off scripts that run independently.

---

## CLI Tools

### Click

The standard library for building Python command-line interfaces.

- **PyPI:** `pip install click`
- **Documentation:** [click.palletsprojects.com](https://click.palletsprojects.com/)
- **License:** BSD-3-Clause
- **Strengths:**
  - Decorator-based command definition
  - Automatic help text generation
  - Nested command groups
  - Input validation and type conversion
  - Used by Flask, AWS CLI, and many major projects

```python
import click

@click.group()
def cli():
    """Damon Tax CLI - Amazon sales tax automation."""
    pass

@cli.command()
@click.option("--state", required=True, help="Two-letter state code")
@click.option("--quarter", type=click.Choice(["Q1", "Q2", "Q3", "Q4"]))
def report(state, quarter):
    """Generate a tax report for a specific state and quarter."""
    click.echo(f"Generating {quarter} report for {state}...")

@cli.command()
@click.option("--year", default=2026, help="Tax year to check")
def nexus(year):
    """Check economic nexus status across all states."""
    click.echo(f"Checking nexus thresholds for {year}...")
```

### Typer

Modern CLI framework built on Click, using Python type hints.

- **PyPI:** `pip install typer`
- **Documentation:** [typer.tiangolo.com](https://typer.tiangolo.com/)
- **License:** MIT
- **Strengths:**
  - Type-hint-based argument/option definition (less boilerplate than Click)
  - Auto-completion generation
  - Built on Click (compatible with Click plugins)
  - Created by the FastAPI author (consistent API design philosophy)

```python
import typer

app = typer.Typer(help="Damon Tax CLI - Amazon sales tax automation.")

@app.command()
def report(state: str, quarter: str = "Q1"):
    """Generate a tax report for a specific state and quarter."""
    typer.echo(f"Generating {quarter} report for {state}...")

@app.command()
def nexus(year: int = 2026):
    """Check economic nexus status across all states."""
    typer.echo(f"Checking nexus thresholds for {year}...")
```

### Rich

Beautiful terminal output: tables, progress bars, syntax highlighting, panels.

- **PyPI:** `pip install rich`
- **Documentation:** [rich.readthedocs.io](https://rich.readthedocs.io/)
- **License:** MIT
- **Strengths:**
  - Rich tables with borders, colors, alignment
  - Progress bars for long-running report downloads
  - Syntax-highlighted output
  - Markdown rendering in the terminal
  - Pairs perfectly with Typer (Typer uses Rich internally)

```python
from rich.console import Console
from rich.table import Table

console = Console()

table = Table(title="Nexus Status - 2026")
table.add_column("State", style="cyan")
table.add_column("Revenue", justify="right", style="green")
table.add_column("Threshold", justify="right")
table.add_column("Status", style="bold")

table.add_row("CA", "$150,000", "$500,000", "[yellow]Below[/yellow]")
table.add_row("TX", "$520,000", "$500,000", "[red]EXCEEDED[/red]")
table.add_row("WA", "$498,000", "$100,000", "[red]EXCEEDED[/red]")

console.print(table)
```

### Recommendation

Use **Typer** + **Rich** for the CLI. Typer gives a clean, modern interface with minimal boilerplate; Rich provides polished terminal output for reports and status displays. Both are maintained by well-known Python community members and work together seamlessly.

---

## Summary: Recommended Stack

| Layer | Primary Choice | Alternative |
|---|---|---|
| **Amazon SP-API** | python-amazon-sp-api | Direct httpx calls |
| **Tax rates** | Custom (SST files + zip.tax API) | taxjar-python (if keeping TaxJar) |
| **Data processing** | pandas | polars (for large datasets) |
| **PDF generation** | WeasyPrint | ReportLab |
| **Web framework** | FastAPI | Streamlit (dashboards) |
| **Database** | SQLite (dev) / PostgreSQL (prod) | -- |
| **ORM** | SQLAlchemy | -- |
| **Scheduling** | APScheduler | Celery (if scaling needed) |
| **CLI** | Typer + Rich | Click |

### Installation (All Core Dependencies)

```bash
pip install python-amazon-sp-api pandas openpyxl sqlalchemy \
    fastapi uvicorn apscheduler typer rich weasyprint
```

Or with uv (as configured in this project):

```bash
uv add python-amazon-sp-api pandas openpyxl sqlalchemy \
    fastapi uvicorn apscheduler typer rich weasyprint
```

---

## Sources

- python-amazon-sp-api: [github.com/saleweaver/python-amazon-sp-api](https://github.com/saleweaver/python-amazon-sp-api)
- Amazon SP-API documentation: [developer-docs.amazon.com/sp-api](https://developer-docs.amazon.com/sp-api/)
- pandas: [pandas.pydata.org](https://pandas.pydata.org/)
- polars: [pola.rs](https://pola.rs/)
- openpyxl: [openpyxl.readthedocs.io](https://openpyxl.readthedocs.io/)
- ReportLab: [reportlab.com](https://www.reportlab.com/)
- FPDF2: [py-pdf.github.io/fpdf2](https://py-pdf.github.io/fpdf2/)
- WeasyPrint: [courtbouillon.org/weasyprint](https://www.courtbouillon.org/weasyprint)
- FastAPI: [fastapi.tiangolo.com](https://fastapi.tiangolo.com/)
- Streamlit: [streamlit.io](https://streamlit.io/)
- Flask: [flask.palletsprojects.com](https://flask.palletsprojects.com/)
- SQLAlchemy: [sqlalchemy.org](https://www.sqlalchemy.org/)
- psycopg: [psycopg.org](https://www.psycopg.org/)
- APScheduler: [apscheduler.readthedocs.io](https://apscheduler.readthedocs.io/)
- Celery: [docs.celeryq.dev](https://docs.celeryq.dev/)
- Click: [click.palletsprojects.com](https://click.palletsprojects.com/)
- Typer: [typer.tiangolo.com](https://typer.tiangolo.com/)
- Rich: [rich.readthedocs.io](https://rich.readthedocs.io/)
- taxjar-python: [github.com/taxjar/taxjar-python](https://github.com/taxjar/taxjar-python)
- zip.tax: [zip.tax](https://zip.tax/) / [github.com/ZipTax/sales-tax-code-samples](https://github.com/ZipTax/sales-tax-code-samples)
