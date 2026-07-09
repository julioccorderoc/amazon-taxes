"""Tests for amazon_taxes.cli — CLI command invocation."""

from __future__ import annotations

from pathlib import Path

from click.testing import CliRunner

from amazon_taxes.cli import app


class TestImportCommand:
    def test_import_requires_period_flag(self) -> None:
        runner = CliRunner()
        result = runner.invoke(app, ["import", "fake.csv"])
        assert result.exit_code != 0

    def test_import_rejects_nonexistent_file(self) -> None:
        runner = CliRunner()
        result = runner.invoke(app, ["import", "nonexistent.csv", "--period", "2026-03"])
        assert result.exit_code != 0

    def test_import_success(self, tmp_path: Path, monkeypatch: object) -> None:
        """Import command normalizes and saves a file."""
        monkeypatch.chdir(tmp_path)  # type: ignore[attr-defined]
        fixture = Path(__file__).parent / "fixtures" / "sample_tax_report.tsv"
        runner = CliRunner()
        result = runner.invoke(app, ["import", str(fixture), "--period", "Q1-2026"])
        assert result.exit_code == 0
        assert (tmp_path / "data" / "sales_tax_Q1-2026.csv").is_file()

    def test_import_rejects_invalid_period(self) -> None:
        runner = CliRunner()
        result = runner.invoke(app, ["import", "fake.csv", "--period", "garbage"])
        assert result.exit_code != 0


class TestReportCommand:
    def test_report_requires_states(self) -> None:
        runner = CliRunner()
        result = runner.invoke(app, ["report", "--period", "Q1-2026"])
        assert result.exit_code != 0

    def test_report_requires_period(self) -> None:
        runner = CliRunner()
        result = runner.invoke(app, ["report", "--states", "WA"])
        assert result.exit_code != 0

    def test_report_success(self, tmp_path: Path, monkeypatch: object) -> None:
        """Report command generates output from cached data."""
        monkeypatch.chdir(tmp_path)  # type: ignore[attr-defined]
        # First import to seed data
        fixture = Path(__file__).parent / "fixtures" / "sample_tax_report.tsv"
        runner = CliRunner()
        runner.invoke(app, ["import", str(fixture), "--period", "Q1-2026"])
        # Now run report
        result = runner.invoke(app, ["report", "--states", "WA", "--period", "Q1-2026"])
        assert result.exit_code == 0
        assert "WA" in result.output

    def test_report_missing_cache(self, tmp_path: Path, monkeypatch: object) -> None:
        """Report shows helpful error when no cached data exists."""
        monkeypatch.chdir(tmp_path)  # type: ignore[attr-defined]
        runner = CliRunner()
        result = runner.invoke(app, ["report", "--states", "WA", "--period", "Q1-2026"])
        assert result.exit_code != 0


class TestImportForce:
    def test_import_reuses_cache_without_force(self, tmp_path: Path, monkeypatch: object) -> None:
        monkeypatch.chdir(tmp_path)  # type: ignore[attr-defined]
        fixture = Path(__file__).parent / "fixtures" / "sample_tax_report.tsv"
        runner = CliRunner()
        runner.invoke(app, ["import", str(fixture), "--period", "Q1-2026"])
        result = runner.invoke(app, ["import", str(fixture), "--period", "Q1-2026"])
        assert result.exit_code == 0
        assert "cached" in result.output.lower()  # stale cache reused

    def test_import_force_renormalizes(self, tmp_path: Path, monkeypatch: object) -> None:
        monkeypatch.chdir(tmp_path)  # type: ignore[attr-defined]
        fixture = Path(__file__).parent / "fixtures" / "sample_tax_report.tsv"
        runner = CliRunner()
        runner.invoke(app, ["import", str(fixture), "--period", "Q1-2026"])
        result = runner.invoke(app, ["import", str(fixture), "--period", "Q1-2026", "--force"])
        assert result.exit_code == 0
        assert "Saved" in result.output  # re-normalized, not cache-reused


class TestImportDataErrors:
    def test_no_state_rows_clean_error(self, tmp_path: Path, monkeypatch: object) -> None:
        monkeypatch.chdir(tmp_path)  # type: ignore[attr-defined]
        csv = tmp_path / "county.csv"
        csv.write_text(
            "Order_ID,Order_Date,Ship_To_State,Jurisdiction_Level,"
            "Tax_Collection_Model,TaxExclusive_Selling_Price,Total_Tax_Collected_By_Amazon\n"
            "c1,2026-02-01+00:00,WA,County,MarketplaceFacilitator,50,5\n"
        )
        runner = CliRunner()
        result = runner.invoke(app, ["import", str(csv), "--period", "Q1-2026"])
        assert result.exit_code != 0
        assert "State-level" in result.stderr  # clean message, not a traceback
        assert result.exception is None or isinstance(result.exception, SystemExit)


class TestReportReconciliation:
    def _seed(self, tmp_path: Path) -> CliRunner:
        fixture = Path(__file__).parent / "fixtures" / "sample_tax_report.tsv"
        runner = CliRunner()
        runner.invoke(app, ["import", str(fixture), "--period", "Q1-2026"])
        return runner

    def test_prints_reconciliation_to_stderr(self, tmp_path: Path, monkeypatch: object) -> None:
        monkeypatch.chdir(tmp_path)  # type: ignore[attr-defined]
        runner = self._seed(tmp_path)
        result = runner.invoke(app, ["report", "--states", "WA", "--period", "Q1-2026"])
        assert result.exit_code == 0
        assert "Rows read" in result.stderr

    def test_zero_match_state_shown_and_warned(self, tmp_path: Path, monkeypatch: object) -> None:
        monkeypatch.chdir(tmp_path)  # type: ignore[attr-defined]
        runner = self._seed(tmp_path)
        # FL has no rows in the fixture — a genuine zero-match state.
        result = runner.invoke(app, ["report", "--states", "WA,FL", "--period", "Q1-2026"])
        assert result.exit_code == 0
        assert "FL" in result.output  # explicit $0.00 row, not silently absent
        assert "FL" in result.stderr and "ZERO" in result.stderr.upper()


class TestPullCommand:
    def test_pull_requires_period(self) -> None:
        runner = CliRunner()
        result = runner.invoke(app, ["pull"])
        assert result.exit_code != 0
