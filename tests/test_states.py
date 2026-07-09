"""Tests for amazon_taxes.states — Ship_To_State canonicalization.

Regression coverage for the silent state-drop bug: messy Amazon state values
(full names, mixed casing, whitespace) must map to canonical USPS 2-letter codes
so they are not dropped by the report's exact-match state filter.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from amazon_taxes.states import normalize_state, normalize_state_series


class TestNormalizeStateScalar:
    def test_clean_code_passthrough(self) -> None:
        assert normalize_state("WA") == "WA"

    def test_lowercase_code_uppercased(self) -> None:
        assert normalize_state("wa") == "WA"

    def test_mixed_case_code(self) -> None:
        assert normalize_state("Nc") == "NC"

    def test_surrounding_whitespace_stripped(self) -> None:
        assert normalize_state("  WA  ") == "WA"

    def test_full_name_title_case(self) -> None:
        assert normalize_state("Ohio") == "OH"

    def test_full_name_upper(self) -> None:
        assert normalize_state("OHIO") == "OH"

    def test_full_name_lower(self) -> None:
        assert normalize_state("north carolina") == "NC"

    def test_full_name_washington(self) -> None:
        assert normalize_state("Washington") == "WA"

    def test_district_of_columbia(self) -> None:
        assert normalize_state("District of Columbia") == "DC"

    def test_territory_puerto_rico(self) -> None:
        assert normalize_state("Puerto Rico") == "PR"

    def test_empty_string_is_none(self) -> None:
        assert normalize_state("") is None

    def test_whitespace_only_is_none(self) -> None:
        assert normalize_state("   ") is None

    def test_nan_is_none(self) -> None:
        assert normalize_state(np.nan) is None

    def test_python_none_is_none(self) -> None:
        assert normalize_state(None) is None

    def test_unrecognized_non_us_is_none(self) -> None:
        # A Canadian province is a real value that must NOT masquerade as a US state.
        assert normalize_state("Ontario") is None

    def test_unrecognized_junk_is_none(self) -> None:
        assert normalize_state("XX") is None


class TestNormalizeStateSeries:
    def test_maps_recognized_and_preserves_unrecognized(self) -> None:
        s = pd.Series(["Ohio", "OHIO", "Oh", "North Carolina", "Nc", "WA", "Ontario", ""])
        out, unmatched = normalize_state_series(s)
        # Recognized values collapse to canonical codes.
        assert out.tolist()[:6] == ["OH", "OH", "OH", "NC", "NC", "WA"]
        # Unrecognized non-blank value is preserved (upper), never silently dropped...
        assert out.iloc[6] == "ONTARIO"
        # ...and reported so a human can see it.
        assert unmatched == {"ONTARIO": 1}

    def test_blank_becomes_empty_string_not_dropped(self) -> None:
        s = pd.Series(["WA", "", None])
        out, unmatched = normalize_state_series(s)
        assert out.tolist() == ["WA", "", ""]
        # Blank is not an "unrecognized" value — it is missing, tracked separately by callers.
        assert unmatched == {}

    def test_no_rows_lost(self) -> None:
        s = pd.Series(["Ohio", "Ontario", "", "wa", "Zzz"])
        out, _ = normalize_state_series(s)
        assert len(out) == len(s)
