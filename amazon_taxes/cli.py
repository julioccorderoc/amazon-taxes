"""CLI entry point for amazon-taxes."""

from __future__ import annotations

import sys
from pathlib import Path

import click

from amazon_taxes import api, config, output
from amazon_taxes.aggregator import build_report
from amazon_taxes.loaders import load_and_normalize
from amazon_taxes.models import parse_period

DATA_DIR = Path("data")


@click.group()
def app() -> None:
    """amazon-taxes: Amazon sales tax report processor."""


@app.command(name="import")
@click.argument("file", type=click.Path(exists=True))
@click.option("--quarter", type=str, default=None, help="Quarter period (e.g., Q1-2026)")
@click.option("--year", type=str, default=None, help="Annual period (e.g., 2025)")
@click.option("--semi-annual", type=str, default=None, help="Semi-annual period (e.g., H1-2026)")
@click.option("--month", type=str, default=None, help="Monthly period (e.g., 2026-03)")
def import_cmd(
    file: str,
    quarter: str | None,
    year: str | None,
    semi_annual: str | None,
    month: str | None,
) -> None:
    """Import and normalize an Amazon tax report file."""
    provided = [v for v in (quarter, year, semi_annual, month) if v is not None]
    if len(provided) != 1:
        raise click.UsageError(
            "Provide exactly one of --quarter, --year, --semi-annual, or --month."
        )

    period_str: str = provided[0]

    try:
        parse_period(period_str)
    except ValueError as exc:
        raise click.BadParameter(str(exc), param_hint="period") from exc

    source = Path(file)
    click.echo(f"Reading {source.name}...")

    df = load_and_normalize(source)
    click.echo(f"Normalized {len(df)} order lines.")

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    dest = DATA_DIR / f"sales_tax_{period_str}.csv"
    df.to_csv(dest, index=False)
    click.echo(f"Saved to {dest}")


@app.command()
@click.option("--quarter", type=str, default=None, help="Quarter period (e.g., Q1-2026)")
@click.option("--year", type=str, default=None, help="Annual period (e.g., 2025)")
@click.option("--semi-annual", type=str, default=None, help="Semi-annual period (e.g., H1-2026)")
@click.option("--month", type=str, default=None, help="Monthly period (e.g., 2026-03)")
@click.option("--states", type=str, required=True, help="Comma-separated state codes (e.g., WA,NC,GA)")
@click.option(
    "--format",
    "output_format",
    type=click.Choice(["table", "csv"]),
    default="table",
    help="Output format",
)
@click.option("--output", "output_path", type=click.Path(), default=None, help="Write output to file")
def report(
    quarter: str | None,
    year: str | None,
    semi_annual: str | None,
    month: str | None,
    states: str,
    output_format: str,
    output_path: str | None,
) -> None:
    """Generate filing worksheet reports."""
    provided = [v for v in (quarter, year, semi_annual, month) if v is not None]
    if len(provided) != 1:
        raise click.UsageError(
            "Provide exactly one of --quarter, --year, --semi-annual, or --month."
        )

    period_str: str = provided[0]

    try:
        parse_period(period_str)
    except ValueError as exc:
        raise click.BadParameter(str(exc), param_hint="period") from exc

    state_list = [s.strip().upper() for s in states.split(",") if s.strip()]
    if not state_list:
        raise click.UsageError("--states must contain at least one state code.")

    cache_path = DATA_DIR / f"sales_tax_{period_str}.csv"
    if not cache_path.is_file():
        click.echo(
            f"No data cached for {period_str}. Run one of:\n"
            f"  amazon-taxes import <file> --quarter {period_str}\n"
            f"  amazon-taxes pull --quarter {period_str}",
            err=True,
        )
        sys.exit(1)

    df = build_report(cache_path, period_str, state_list)

    if output_format == "csv":
        content = output.format_csv(df, period_str)
    else:
        content = output.format_table(df, period_str)

    output.write_output(content, output_path)


@app.command()
@click.option("--quarter", type=str, required=True, help="Quarter to fetch (e.g., Q1-2026)")
@click.option("--force", is_flag=True, help="Re-download even if cached")
def pull(quarter: str, force: bool) -> None:
    """Fetch tax report data from Amazon SP-API."""
    config.load_credentials()
    path = api.fetch_report(quarter, force=force)
    click.echo(f"Data ready: {path}")
