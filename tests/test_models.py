"""Tests for amazon_taxes.models — period parsing utilities."""

from __future__ import annotations

from datetime import date

import pytest

from amazon_taxes.models import parse_period


class TestParsePeriod:
    @pytest.mark.parametrize(
        "period, expected_start, expected_end",
        [
            ("Q1-2026", date(2026, 1, 1), date(2026, 3, 31)),
            ("Q2-2026", date(2026, 4, 1), date(2026, 6, 30)),
            ("Q3-2026", date(2026, 7, 1), date(2026, 9, 30)),
            ("Q4-2026", date(2026, 10, 1), date(2026, 12, 31)),
        ],
    )
    def test_quarters(
        self, period: str, expected_start: date, expected_end: date
    ) -> None:
        start, end = parse_period(period)
        assert start == expected_start
        assert end == expected_end

    @pytest.mark.parametrize(
        "period, expected_start, expected_end",
        [
            ("H1-2026", date(2026, 1, 1), date(2026, 6, 30)),
            ("H2-2026", date(2026, 7, 1), date(2026, 12, 31)),
        ],
    )
    def test_halves(
        self, period: str, expected_start: date, expected_end: date
    ) -> None:
        start, end = parse_period(period)
        assert start == expected_start
        assert end == expected_end

    def test_annual(self) -> None:
        start, end = parse_period("2025")
        assert start == date(2025, 1, 1)
        assert end == date(2025, 12, 31)

    @pytest.mark.parametrize(
        "period, expected_start, expected_end",
        [
            ("2026-01", date(2026, 1, 1), date(2026, 1, 31)),
            ("2026-02", date(2026, 2, 1), date(2026, 2, 28)),
            ("2026-03", date(2026, 3, 1), date(2026, 3, 31)),
            ("2026-12", date(2026, 12, 1), date(2026, 12, 31)),
        ],
    )
    def test_months(
        self, period: str, expected_start: date, expected_end: date
    ) -> None:
        start, end = parse_period(period)
        assert start == expected_start
        assert end == expected_end

    def test_lowercase_quarter(self) -> None:
        start, _ = parse_period("q1-2026")
        assert start == date(2026, 1, 1)

    @pytest.mark.parametrize(
        "bad_input",
        ["Q5-2026", "Q0-2026", "H3-2026", "garbage", "", "Q1", "H0-2026", "2026-00", "2026-13"],
    )
    def test_invalid_raises(self, bad_input: str) -> None:
        with pytest.raises(ValueError):
            parse_period(bad_input)
