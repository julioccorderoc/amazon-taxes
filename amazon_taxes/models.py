"""Period parsing utilities for Amazon tax reports.

Supports quarter (Q1-2026), half (H1-2026), month (2026-03), and annual (2025) formats.
"""

from __future__ import annotations

import calendar
import re
from datetime import date


_QUARTER_MONTHS: dict[int, tuple[int, int]] = {
    1: (1, 3),
    2: (4, 6),
    3: (7, 9),
    4: (10, 12),
}

_HALF_MONTHS: dict[int, tuple[int, int]] = {
    1: (1, 6),
    2: (7, 12),
}


def parse_period(period_str: str) -> tuple[date, date]:
    """Parse a period string into a (start_date, end_date) range.

    Supported formats:
        Q1-2026 through Q4  (quarter)
        H1-2026 through H2  (semi-annual)
        2025                 (annual)
        2026-03              (month)
    """
    s = period_str.strip()

    # Quarter: Q1-2026
    m = re.fullmatch(r"[Qq](\d)-(\d{4})", s)
    if m:
        q, year = int(m.group(1)), int(m.group(2))
        if q < 1 or q > 4:
            raise ValueError(f"Invalid quarter: {period_str!r}")
        start_month, end_month = _QUARTER_MONTHS[q]
        last_day = calendar.monthrange(year, end_month)[1]
        return date(year, start_month, 1), date(year, end_month, last_day)

    # Half: H1-2026
    m = re.fullmatch(r"[Hh](\d)-(\d{4})", s)
    if m:
        h, year = int(m.group(1)), int(m.group(2))
        if h < 1 or h > 2:
            raise ValueError(f"Invalid half: {period_str!r}")
        start_month, end_month = _HALF_MONTHS[h]
        last_day = calendar.monthrange(year, end_month)[1]
        return date(year, start_month, 1), date(year, end_month, last_day)

    # Month: 2026-03
    m = re.fullmatch(r"(\d{4})-(\d{2})", s)
    if m:
        year, month = int(m.group(1)), int(m.group(2))
        if month < 1 or month > 12:
            raise ValueError(f"Invalid month: {period_str!r}")
        last_day = calendar.monthrange(year, month)[1]
        return date(year, month, 1), date(year, month, last_day)

    # Bare year: 2025
    m = re.fullmatch(r"(\d{4})", s)
    if m:
        year = int(m.group(1))
        return date(year, 1, 1), date(year, 12, 31)

    raise ValueError(f"Invalid period format: {period_str!r}")
