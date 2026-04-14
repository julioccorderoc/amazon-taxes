"""Tests for amazon_taxes.cli — CLI command invocation."""

from __future__ import annotations

from click.testing import CliRunner

from amazon_taxes.cli import app


class TestImportCommand:
    def test_import_requires_period_flag(self) -> None:
        runner = CliRunner()
        result = runner.invoke(app, ["import", "fake.csv"])
        assert result.exit_code != 0
        assert "exactly one" in result.output.lower() or result.exit_code == 2

    def test_import_rejects_nonexistent_file(self) -> None:
        runner = CliRunner()
        result = runner.invoke(app, ["import", "nonexistent.csv", "--month", "2026-03"])
        assert result.exit_code != 0


class TestReportCommand:
    def test_report_requires_states(self) -> None:
        runner = CliRunner()
        result = runner.invoke(app, ["report", "--quarter", "Q1-2026"])
        assert result.exit_code != 0

    def test_report_requires_period(self) -> None:
        runner = CliRunner()
        result = runner.invoke(app, ["report", "--states", "WA"])
        assert result.exit_code != 0


class TestPullCommand:
    def test_pull_requires_quarter(self) -> None:
        runner = CliRunner()
        result = runner.invoke(app, ["pull"])
        assert result.exit_code != 0
