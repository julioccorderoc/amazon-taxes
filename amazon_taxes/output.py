"""Output formatters for filing reports: Rich terminal table and CSV."""

from __future__ import annotations

import io

import click
import pandas as pd
from rich.console import Console
from rich.table import Table


def _fmt_currency(value: float) -> str:
    return f"${value:,.2f}"


def format_table(df: pd.DataFrame, period_str: str) -> str:
    """Format the aggregated DataFrame as a Rich terminal table."""
    table = Table(title=f"amazon-taxes \u2014 {period_str} Filing Report")

    table.add_column("State", justify="left")
    table.add_column("Gross Sales", justify="right")
    table.add_column("MF Sales", justify="right")
    table.add_column("Taxable Sales", justify="right")
    table.add_column("Tax Collected\n(Marketplace)", justify="right")
    table.add_column("Tax Owed", justify="right")

    for _, row in df.iterrows():
        table.add_row(
            row["state"],
            _fmt_currency(row["gross_sales"]),
            _fmt_currency(row["mf_sales"]),
            _fmt_currency(row["taxable_sales"]),
            _fmt_currency(row["tax_collected_marketplace"]),
            _fmt_currency(row["tax_owed"]),
        )

    table.add_section()
    table.add_row(
        "TOTAL",
        _fmt_currency(df["gross_sales"].sum()),
        _fmt_currency(df["mf_sales"].sum()),
        _fmt_currency(df["taxable_sales"].sum()),
        _fmt_currency(df["tax_collected_marketplace"].sum()),
        _fmt_currency(df["tax_owed"].sum()),
    )

    buf = io.StringIO()
    console = Console(file=buf, force_terminal=True)
    console.print(table)
    return buf.getvalue()


def format_csv(df: pd.DataFrame, period_str: str) -> str:
    """Format the aggregated DataFrame as CSV."""
    output = df.copy()
    if "period" not in output.columns:
        output.insert(1, "period", period_str)
    else:
        output["period"] = period_str

    cols = [
        "state",
        "period",
        "gross_sales",
        "mf_sales",
        "taxable_sales",
        "tax_collected_marketplace",
        "tax_owed",
    ]
    output = output[cols]

    buf = io.StringIO()
    output.to_csv(buf, index=False, lineterminator="\n", float_format="%.2f")
    return buf.getvalue()


def write_output(content: str, output_path: str | None = None) -> None:
    """Write content to a file or stdout."""
    if output_path is not None:
        with open(output_path, "w") as f:
            f.write(content)
    else:
        click.echo(content)
