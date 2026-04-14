# RFC-001: Unify the Tax Report Pipeline

## Problem

The tax report pipeline is split across 4 tightly-coupled modules that the CLI must orchestrate in the correct sequence:

- **`api.py`** (111 lines, 0 tests) mixes 7 concerns: credential loading, SP-API client construction, report polling with exponential backoff, document download, gzip decompression, TSV normalization, caching, and `click.echo` progress output. It imports from `config`, `loaders`, and `models`.
- **`loaders.py`** normalizes two file formats to the same schema, but the CLI must manually wire the output to a cache file.
- **`aggregator.build_report(data_path, period_str, states)`** chains load -> filter_period -> filter_states -> aggregate with implicit ordering. It re-reads from the cache CSV that another module wrote.
- **`config.py`** owns cache paths with a fragile `DATA_DIR = Path("data")` relative path.

The CLI (`cli.py`) contains 20-30 lines of orchestration per command, and each command must know the correct module-call sequence. Adding a new data source or report type requires touching multiple modules.

### Modules involved

- `amazon_taxes/api.py`
- `amazon_taxes/loaders.py`
- `amazon_taxes/aggregator.py`
- `amazon_taxes/config.py`
- `amazon_taxes/cli.py`

## Designs Explored

### Design A: Minimal Facade (`TaxPipeline` class)

Single class with 2 methods (`ingest`, `report`) + `TaxReport` result object with output helpers. A `ReportFetcher` Protocol is the only seam for SP-API.

**Strengths**: Dead-simple for callers, 2-method surface. CLI commands shrink to 3-5 lines each. Programmatic use (notebooks, agents) is unlocked.
**Weaknesses**: One more abstraction layer over a ~400-line codebase. `TaxReport` couples output formatting to the result object.

### Design B: Ports & Adapters (`TaxDataSource` Protocol)

Abstract `TaxDataSource` protocol with `CsvFileSource`, `SpApiSource`, and `InMemorySource` adapters. A `pipeline.ingest()` function consumes the port and handles caching.

**Strengths**: Maximum testability -- SP-API adapter is the only mock boundary. Adding new sources (Shopify, database) means one new class. `sp_api` becomes a lazy import.
**Weaknesses**: 5 new files replacing 1 monolithic `api.py`. Indirection cost for a small project.

### Design C: CLI-Optimized Facade

Three standalone functions: `import_and_cache()`, `pull_and_cache()`, `generate_report()`. Pure orchestration on top of unchanged lower modules.

**Strengths**: Zero-risk refactor -- no function signatures change in lower modules. CLI commands shrink immediately. Incremental path.
**Weaknesses**: Doesn't fix the `click.echo` coupling in `api.py`. Doesn't make SP-API testable. Thin layer over the same coupling.

## Recommended Approach: Hybrid A+B

Combine the minimal `TaxPipeline` interface from Design A with the `ReportFetcher` Protocol from Design B:

```python
# amazon_taxes/pipeline.py

class ReportFetcher(Protocol):
    """Port: fetches raw report content from an external source."""
    def fetch(self, period_str: str) -> str: ...

@dataclass(frozen=True)
class TaxReport:
    data: pd.DataFrame    # aggregated filing rows
    period: str
    states: list[str]

    def as_table(self) -> str: ...
    def as_csv(self) -> str: ...

class TaxPipeline:
    def __init__(self, data_dir: Path = Path("data"),
                 fetcher: ReportFetcher | None = None) -> None: ...

    def ingest(self, source: str | Path, period: str,
               *, force: bool = False) -> Path: ...

    def report(self, period: str, states: list[str]) -> TaxReport: ...
```

**Why this hybrid**: The `TaxPipeline` gives callers a simple 2-method interface. The `ReportFetcher` Protocol isolates the SP-API external dependency (category 4: mock at boundary) without requiring the full 5-file adapter hierarchy of Design B. One production `SpApiFetcher` class wraps the current `api.py` logic. Tests inject a `FakeFetcher` that returns fixture TSV content.

## Dependency Strategy

| Dependency | Category | Strategy |
|---|---|---|
| SP-API (network) | True external (4) | `ReportFetcher` Protocol injection. Production: `SpApiFetcher`. Tests: `FakeFetcher`. |
| File I/O (cache) | Local-substitutable (2) | Constructor `data_dir: Path` injection. Tests: `tmp_path`. |
| Click (UI) | In-process (1) | Evicted from all non-CLI modules. Pipeline returns values. |
| pandas | In-process (1) | Internal detail. `TaxReport.data` exposes DataFrame intentionally. |

## Testing Strategy

### New boundary tests to write
- `test_pipeline.py`: Full pipeline tests via `TaxPipeline` with `FakeFetcher` and `tmp_path`
- `test_sp_api_adapter.py`: Mock `sp_api.ReportsV2` to test the adapter boundary only
- Integration test: `ingest("sp-api", period) -> report(period, states)` end-to-end with fixtures

### Old tests to replace
- `test_cli.py` import/report/pull tests become thin (verify CLI arg parsing only)
- `test_config.py` cache path tests absorbed into pipeline boundary tests
- `test_aggregator.py` `TestBuildReport` class replaced by pipeline tests

### Test environment needs
- `FakeFetcher` in `tests/conftest.py` returning fixture TSV content
- `tmp_path` for cache isolation (already used)

## Implementation Recommendations

### What the module should own
- All orchestration: ingesting from any source, caching, building reports
- Cache management (paths, existence checks, invalidation)
- Format detection and normalization dispatch

### What it should hide
- SP-API polling, backoff, credential loading (behind `ReportFetcher`)
- CSV vs TSV format differences (behind `loaders`)
- Aggregation pipeline ordering (load -> filter -> aggregate)

### What it should expose
- `TaxPipeline.ingest(source, period)` -> Path
- `TaxPipeline.report(period, states)` -> TaxReport
- `TaxReport.as_table()` / `TaxReport.as_csv()` / `TaxReport.data`

### Migration path
1. Create `pipeline.py` with `TaxPipeline`, `ReportFetcher`, `TaxReport`
2. Create `SpApiFetcher` class wrapping current `api.fetch_report` logic
3. Update `cli.py` commands to use `TaxPipeline`
4. Remove `click.echo` calls from `api.py` (see RFC-003)
5. Write pipeline boundary tests
6. Deprecate direct `aggregator.build_report()` calls from CLI
