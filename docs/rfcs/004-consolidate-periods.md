# RFC-004: Consolidate Period Handling

## Problem

Period handling is duplicated and inconsistent across the CLI:

- **`cli.py`** lines 15-34: `_resolve_period(quarter, year, semi_annual, month)` is 18 lines that validate exactly one of 4 flags was provided, then delegates to `parse_period()` which already validates all formats.
- Every command repeats 4 `@click.option` decorators (`--quarter`, `--year`, `--semi-annual`, `--month`) -- 12 decorators total across 3 commands.
- **`pull` command** only accepts `--quarter` with no documented reason, while `import` and `report` accept all 4 formats. `api.fetch_report()` already calls `parse_period()` internally and works with any format.
- **`parse_period()`** in `models.py` is called 3+ times for the same string in a single pipeline run (CLI validation, aggregator filtering, API date range).

### Modules involved

- `amazon_taxes/cli.py` (`_resolve_period` + 12 option decorators)
- `amazon_taxes/models.py` (`parse_period()`)

## Designs Explored

### Design A: Single `--period` Flag

Replace all 4 flags with one `--period` / `-p` flag on all commands. A 5-line Click callback validates via `parse_period()`. Delete `_resolve_period()` entirely.

**Strengths**: Maximum DRY -- 12 decorators become 3. `_resolve_period` (18 lines) becomes a 5-line callback. `pull` gains all period formats for free. Adding new formats (e.g., `W12-2026`) requires zero CLI changes.
**Weaknesses**: Loses explicit flag names in `--help` (`--quarter` was self-documenting). Tab completion no longer hints at specific period types.

### Design B: Keep Flags, Delegate Validation

Keep 4 flags but extract them into a `@period_options` decorator. Reduce `_resolve_period` to 8 lines of pure muxing + delegation. Extend `pull` to accept all 4 flags.

**Strengths**: Full backward compatibility. Existing CLI invocations unchanged. Flag names remain self-documenting in `--help`.
**Weaknesses**: Still 4 separate flags per command. `_resolve_period` still exists as a shim. More code than Design A.

### Design C: `Period` Dataclass

`Period` frozen dataclass with `from_string()` factory, `.start`/`.end` properties, `.filename_stem`, `.contains(date)`. Replaces raw `period_str: str` throughout the entire pipeline. `parse_period()` becomes a backward-compat shim.

**Strengths**: Parse once, use everywhere (eliminates 2 redundant `parse_period` calls). Type safety -- `period: Period` proves validation happened. Rich API with `.start`, `.end`, `.contains()`. Testability via factory methods.
**Weaknesses**: Every function taking `period_str: str` changes signature (6 functions across 4 modules). Largest migration of the three designs.

## Recommended Approach: Design A (Single `--period` Flag)

```python
# amazon_taxes/cli.py

def _validate_period(ctx, param, value):
    """Click callback: validate period string via parse_period()."""
    try:
        parse_period(value)
    except ValueError as exc:
        raise click.BadParameter(str(exc)) from exc
    return value

@app.command(name="import")
@click.argument("file", type=click.Path(exists=True))
@click.option("--period", "-p", required=True,
              callback=_validate_period, expose_value=True,
              help="Time period: Q1-2026, H1-2026, 2026-03, or 2026")
def import_cmd(file: str, period: str) -> None:
    ...

@app.command()
@click.option("--period", "-p", required=True, callback=_validate_period,
              help="Time period: Q1-2026, H1-2026, 2026-03, or 2026")
@click.option("--states", required=True, help="Comma-separated state codes")
@click.option("--output-format", type=click.Choice(["table", "csv"]), default="table")
@click.option("--output", "output_path", default=None)
def report(period: str, states: str, output_format: str, output_path: str | None) -> None:
    ...

@app.command()
@click.option("--period", "-p", required=True, callback=_validate_period,
              help="Time period: Q1-2026, H1-2026, 2026-03, or 2026")
@click.option("--force", is_flag=True)
def pull(period: str, force: bool) -> None:
    ...
```

**Why Design A over B or C**: Design A is the cleanest DRY win. The 4 separate flags existed because the CLI layer was doing format-specific routing that `parse_period()` already handles. A single `--period` flag with a validation callback is the honest interface -- the CLI accepts a string, `parse_period()` decides if it's valid. Design C's `Period` dataclass is architecturally appealing but changes 6 function signatures across 4 modules for a parse that takes microseconds -- premature optimization of developer ergonomics at high migration cost.

The `--help` discoverability loss is mitigated by the `help=` string listing all 4 accepted formats.

## Dependency Strategy

**Category 1: Pure in-process.** Changes only `cli.py` and `tests/test_cli.py`. `parse_period()` in `models.py` is unchanged. `api.fetch_report()` and `aggregator.build_report()` already accept arbitrary period strings.

## Testing Strategy

### New boundary tests to write
- Test `_validate_period` callback directly with valid/invalid inputs
- Test each command with `--period` flag using various formats (Q1-2026, 2026-03, H1-2026, 2025)

### Old tests to replace
- `test_cli.py` tests using `--quarter`, `--year`, `--month`, `--semi-annual` flags updated to `--period`
- Tests for `_resolve_period` mutual-exclusion logic deleted (no longer needed)

### Test environment needs
- None -- Click's `CliRunner` already used

## Implementation Recommendations

### What the module should own
- CLI argument parsing and Click-specific validation
- Mapping user input to the `period_str` format that downstream modules accept

### What it should hide
- Period format detection (delegated entirely to `parse_period()`)
- Flag mutual-exclusion logic (eliminated by single flag)

### What it should expose
- `--period` / `-p` flag on all 3 commands with consistent behavior

### Migration path
1. Add `_validate_period` callback to `cli.py`
2. Replace 4 `@click.option` decorators with single `--period` on `import_cmd`
3. Replace 4 `@click.option` decorators with single `--period` on `report`
4. Replace `--quarter` with `--period` on `pull`
5. Delete `_resolve_period()` function
6. Update `tests/test_cli.py` invocations
7. Update `CLAUDE.md` command examples

### Dependency ordering
- Independent of all other RFCs
- Can be done first as a quick win
