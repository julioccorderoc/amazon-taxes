"""CLI entry point for amazon-taxes."""

from __future__ import annotations

import logging
import sys

import click

from amazon_taxes import api, config, output
from amazon_taxes.models import parse_period
from amazon_taxes.pipeline import TaxPipeline


def _configure_logging() -> None:
    """Make loader warnings (unparseable numbers, unrecognized states) visible.

    Without this, warnings rely on Python's last-resort handler and are easy to
    miss. Route them to stderr with a clear prefix so data-quality issues in a
    tax report are never silent.
    """
    logging.basicConfig(
        level=logging.WARNING,
        format="%(levelname)s: %(message)s",
        stream=sys.stderr,
    )


def _validate_period(
    ctx: click.Context, param: click.Parameter, value: str
) -> str:
    """Click callback: validate period string via parse_period()."""
    try:
        parse_period(value)
    except ValueError as exc:
        raise click.BadParameter(str(exc)) from exc
    return value


@click.group()
def app() -> None:
    """amazon-taxes: Amazon sales tax report processor."""
    _configure_logging()


@app.command(name="import")
@click.argument("file", type=click.Path(exists=True))
@click.option("--period", "-p", required=True, callback=_validate_period,
              expose_value=True, help="Time period: Q1-2026, H1-2026, 2026-03, or 2026")
@click.option("--force", is_flag=True, help="Re-normalize even if cached data exists")
def import_cmd(file: str, period: str, force: bool) -> None:
    """Import and normalize an Amazon tax report file."""
    pipeline = TaxPipeline(on_progress=click.echo)
    try:
        path = pipeline.ingest(file, period, force=force)
    except ValueError as exc:
        click.echo(f"Error: {exc}", err=True)
        sys.exit(1)
    click.echo(f"Saved to {path}")


@app.command()
@click.option("--period", "-p", required=True, callback=_validate_period,
              expose_value=True, help="Time period: Q1-2026, H1-2026, 2026-03, or 2026")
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
    period: str,
    states: str,
    output_format: str,
    output_path: str | None,
) -> None:
    """Generate filing worksheet reports."""
    state_list = [s.strip().upper() for s in states.split(",") if s.strip()]
    if not state_list:
        raise click.UsageError("--states must contain at least one state code.")

    pipeline = TaxPipeline()
    try:
        result = pipeline.report(period, state_list)
    except FileNotFoundError:
        click.echo(
            f"No data cached for {period}. Run one of:\n"
            f"  amazon-taxes import <file> --period {period}\n"
            f"  amazon-taxes pull --period {period}",
            err=True,
        )
        sys.exit(1)

    content = result.as_csv() if output_format == "csv" else result.as_table()
    output.write_output(content, output_path)

    # Surface row-count reconciliation and any warnings on stderr so silent
    # data loss becomes visible without polluting the report on stdout.
    if result.reconciliation is not None:
        click.echo(result.reconciliation.summary(), err=True)


@app.command()
@click.option("--period", "-p", required=True, callback=_validate_period,
              expose_value=True, help="Time period: Q1-2026, H1-2026, 2026-03, or 2026")
@click.option("--force", is_flag=True, help="Re-download even if cached")
def pull(period: str, force: bool) -> None:
    """Fetch tax report data from Amazon SP-API."""
    # Pull still uses api.fetch_report directly (SP-API orchestration with polling)
    config.load_credentials()
    path = api.fetch_report(period, force=force, on_progress=click.echo)
    click.echo(f"Data ready: {path}")
