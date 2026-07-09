"""Canonicalize Ship_To_State values to USPS 2-letter codes.

Amazon Combined Sales Tax Reports carry messy state values — full names,
mixed casing, stray whitespace — alongside clean 2-letter codes. The report's
state filter matches codes exactly, so anything non-canonical was silently
dropped, understating filings. Normalizing here, at ingest, is the fix.

Pure module: no I/O, only pandas for the Series helper.
"""

from __future__ import annotations

import pandas as pd

# 50 states + DC + territories + military "states". USPS abbreviations.
_CODE_TO_NAME: dict[str, str] = {
    "AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas",
    "CA": "California", "CO": "Colorado", "CT": "Connecticut", "DE": "Delaware",
    "FL": "Florida", "GA": "Georgia", "HI": "Hawaii", "ID": "Idaho",
    "IL": "Illinois", "IN": "Indiana", "IA": "Iowa", "KS": "Kansas",
    "KY": "Kentucky", "LA": "Louisiana", "ME": "Maine", "MD": "Maryland",
    "MA": "Massachusetts", "MI": "Michigan", "MN": "Minnesota", "MS": "Mississippi",
    "MO": "Missouri", "MT": "Montana", "NE": "Nebraska", "NV": "Nevada",
    "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico", "NY": "New York",
    "NC": "North Carolina", "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma",
    "OR": "Oregon", "PA": "Pennsylvania", "RI": "Rhode Island", "SC": "South Carolina",
    "SD": "South Dakota", "TN": "Tennessee", "TX": "Texas", "UT": "Utah",
    "VT": "Vermont", "VA": "Virginia", "WA": "Washington", "WV": "West Virginia",
    "WI": "Wisconsin", "WY": "Wyoming",
    "DC": "District of Columbia",
    "PR": "Puerto Rico", "GU": "Guam", "VI": "Virgin Islands",
    "AS": "American Samoa", "MP": "Northern Mariana Islands",
    "AA": "Armed Forces Americas", "AE": "Armed Forces Europe",
    "AP": "Armed Forces Pacific",
}

VALID_CODES: frozenset[str] = frozenset(_CODE_TO_NAME)

# name (lowercased) -> code, plus a few common variants seen in Amazon exports.
_NAME_TO_CODE: dict[str, str] = {name.lower(): code for code, name in _CODE_TO_NAME.items()}
_NAME_TO_CODE.update({
    "washington dc": "DC",
    "washington d.c.": "DC",
    "d.c.": "DC",
    "u.s. virgin islands": "VI",
    "us virgin islands": "VI",
})


def normalize_state(value: object) -> str | None:
    """Return the canonical USPS 2-letter code for a state value, or None.

    Handles clean codes (any casing/whitespace) and full state names.
    Returns None for blank/missing values and for anything not recognized as a
    US state/territory (e.g. a Canadian province) — callers decide how to
    surface those; they must never be dropped silently.
    """
    if value is None:
        return None
    # pandas NaN / floats
    if isinstance(value, float) and pd.isna(value):
        return None
    text = str(value).strip()
    if not text:
        return None

    upper = text.upper()
    if upper in VALID_CODES:
        return upper

    return _NAME_TO_CODE.get(text.lower())


def normalize_state_series(series: pd.Series) -> tuple[pd.Series, dict[str, int]]:
    """Normalize a Series of state values without losing any rows.

    Returns ``(normalized, unmatched_counts)`` where:
      - recognized values become their canonical 2-letter code,
      - blank/missing values become "" (empty string — kept, not dropped),
      - unrecognized non-blank values are preserved as their stripped-uppercase
        form and tallied in ``unmatched_counts`` (keyed by that form) so the
        caller can warn about them.
    """
    unmatched: dict[str, int] = {}

    def _one(value: object) -> str:
        code = normalize_state(value)
        if code is not None:
            return code
        # Distinguish "missing" from "unrecognized but present".
        if value is None or (isinstance(value, float) and pd.isna(value)):
            return ""
        text = str(value).strip()
        if not text:
            return ""
        upper = text.upper()
        unmatched[upper] = unmatched.get(upper, 0) + 1
        return upper

    return series.map(_one), unmatched
