# RFC-003: Decouple Click from Business Logic

## Problem

The Click CLI framework bleeds into business logic modules that should be framework-agnostic:

- **`api.py`** line 9: `import click` -- then 7 `click.echo()` calls (lines 40, 47, 54, 60, 78, 87, 104, 108) for progress messages: "Requesting report...", "Polling status...", "Downloading...", "Normalizing..."
- **`output.py`** line 7: `import click` -- `click.echo()` on line 83 in `write_output()` for stdout output

This makes `api.fetch_report()` unusable from Jupyter notebooks, web APIs, the SKILL.md Claude agent context, or any non-CLI Python caller. It also makes `api.py` untestable without Click's `CliRunner`.

Only `cli.py` should know about Click. Business logic modules should return values and accept callbacks.

### Modules involved

- `amazon_taxes/api.py` (7 `click.echo` calls)
- `amazon_taxes/output.py` (1 `click.echo` call)
- `amazon_taxes/cli.py` (stays as Click's home)

## Designs Explored

### Design A: Replace with stdlib `logging`

Replace every `click.echo(msg)` with `logger.info(msg)`. CLI configures `logging.basicConfig(format="%(message)s", stream=sys.stderr)`. Progress goes to stderr, report data to stdout.

**Strengths**: Zero new dependencies. Logging to stderr enables CSV piping. Every Python context (Jupyter, web, agent) controls verbosity via standard logging config.
**Weaknesses**: `logging.basicConfig` is process-global. Polling messages become DEBUG level (behavior change). No structured progress data.

### Design B: Optional Callback (`on_progress`)

Add `on_progress: Callable[[str], None] = _NOOP` keyword-only param to `fetch_report()` and `write_output()`. CLI passes `click.echo`. Tests pass `list.append`. Notebooks pass `tqdm.update`.

**Strengths**: Maximum flexibility per-callsite. No global configuration. Each caller wires its own output strategy. Clean no-op default means zero overhead when unused.
**Weaknesses**: One extra kwarg per call site (3 places in CLI). Messages are plain strings with no structure.

### Design C: Typed Progress Events

Event dataclass hierarchy (`CacheHit`, `ReportRequested`, `Polling`, `Downloading`, `Normalizing`, `ReportSaved`, `ReportFailed`) with `EventListener` Protocol. CLI subscribes with `ClickProgressListener` using `match`/`case`.

**Strengths**: Rich structured progress. Tests assert on event types, not string parsing. Pipeline stages become first-class API contract.
**Weaknesses**: 9 dataclasses for 9 messages is significant overhead for a ~400-line project. Match/case dispatch in listener must stay in sync with event types.

## Recommended Approach: Design B (Callback)

```python
# Type alias
ProgressCallback = Callable[[str], None]
_NOOP: ProgressCallback = lambda msg: None

# api.py
def fetch_report(
    period_str: str,
    force: bool = False,
    *,
    on_progress: ProgressCallback = _NOOP,
) -> Path:
    ...
    on_progress(f"Requesting report for {period_str}...")
    ...

# output.py
def write_output(
    content: str,
    output_path: str | None = None,
) -> None:
    if output_path is not None:
        with open(output_path, "w") as f:
            f.write(content)
    else:
        print(content, end="")    # replaces click.echo
```

**Why Design B over A or C**: The callback is the right granularity for this project. Design A (logging) is process-global and requires understanding logging configuration -- overkill for 7 progress messages. Design C (events) is architecturally elegant but adds 60+ lines of event hierarchy for a problem that plain strings solve adequately. The callback gives each caller (CLI, test, notebook, agent) full control with zero framework coupling and zero overhead when unused.

Key insight: `output.write_output()` doesn't need a callback at all -- it should just use `print()` for stdout. The `click.echo` there was never about progress; it was about output delivery, and `print()` is the correct primitive.

## Dependency Strategy

**Category 1: Pure in-process.** `Callable[[str], None]` is a stdlib type. No new dependencies. `click` import removed from `api.py` and `output.py`. Only `cli.py` retains `click`.

## Testing Strategy

### New boundary tests to write
- `test_api.py`: Pass `msgs = []; on_progress=msgs.append` to collect progress, assert on message content
- `test_output.py`: Verify `write_output(content)` writes to stdout via `capsys` (no Click dependency)

### Old tests to replace
- `test_cli.py` tests that verify progress messages via `CliRunner.output` become simpler (test callback capture instead)

### Test environment needs
- None -- `list.append` is the test double

## Implementation Recommendations

### What the module should own
- `api.py`: SP-API orchestration, reporting progress via callback
- `output.py`: formatting + file/stdout writing via `print()`

### What it should hide
- How progress is displayed (caller's concern)
- Whether output goes to terminal, file, or pipe (caller's concern)

### What it should expose
- `on_progress` keyword-only parameter with no-op default
- Return values (not side effects) wherever possible

### Migration path
1. Add `ProgressCallback` type alias and `_NOOP` to `api.py`
2. Add `on_progress` kwarg to `fetch_report()`
3. Replace each `click.echo(msg)` with `on_progress(msg)` in `api.py`
4. Replace `click.echo(content)` with `print(content, end="")` in `output.py`
5. Remove `import click` from `api.py` and `output.py`
6. Update `cli.py` call sites to pass `on_progress=click.echo`
7. Replace `raise SystemExit` in `api.py` with proper exceptions (caller decides exit behavior)

### Dependency ordering
- Independent of RFC-002 (schema contract)
- Should be done alongside or before RFC-001 (pipeline unification) since the pipeline will want callback support
- Independent of RFC-004 (period consolidation)
