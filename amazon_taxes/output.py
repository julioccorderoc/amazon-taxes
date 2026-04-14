"""Output formatters for filing reports: Rich terminal table and CSV."""

from __future__ import annotations

import io

import pandas as pd
from rich.console import Console
from rich.table import Table

from amazon_taxes.schema import Col, CSV_COLUMNS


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
            row[Col.STATE],
            _fmt_currency(row[Col.GROSS_SALES]),
            _fmt_currency(row[Col.MF_SALES]),
            _fmt_currency(row[Col.TAXABLE_SALES]),
            _fmt_currency(row[Col.TAX_COLLECTED_MF]),
            _fmt_currency(row[Col.TAX_OWED]),
        )

    table.add_section()
    table.add_row(
        "TOTAL",
        _fmt_currency(df[Col.GROSS_SALES].sum()),
        _fmt_currency(df[Col.MF_SALES].sum()),
        _fmt_currency(df[Col.TAXABLE_SALES].sum()),
        _fmt_currency(df[Col.TAX_COLLECTED_MF].sum()),
        _fmt_currency(df[Col.TAX_OWED].sum()),
    )

    buf = io.StringIO()
    console = Console(file=buf, force_terminal=True)
    console.print(table)
    return buf.getvalue()


def format_csv(df: pd.DataFrame, period_str: str) -> str:
    """Format the aggregated DataFrame as CSV."""
    output = df.copy()
    if Col.PERIOD not in output.columns:
        output.insert(1, Col.PERIOD, period_str)
    else:
        output[Col.PERIOD] = period_str

    output = output[CSV_COLUMNS]

    buf = io.StringIO()
    output.to_csv(buf, index=False, lineterminator="\n", float_format="%.2f")
    return buf.getvalue()


def write_output(content: str, output_path: str | None = None) -> None:
    """Write content to a file or stdout."""
    if output_path is not None:
        with open(output_path, "w") as f:
            f.write(content)
    else:
        print(content, end="")
