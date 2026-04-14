# Test fixtures for amazon-taxes
#
# Sample manual CSV fixture (sample_manual_report.csv):
#   Order 111-0001-0001: WA, OUR_PRICE=$100.00 + SHIPPING=$5.99, tax=$10.07
#   Order 111-0002-0002: NC, OUR_PRICE=$50.00 + SHIPPING=$7.99, tax=$4.06
#   Order 111-0003-0003: CA, OUR_PRICE=$75.00 (no shipping), tax=$7.13
#
# After normalization:
#   WA: gross_sales=$105.99, tax_collected_marketplace=$10.07
#   NC: gross_sales=$57.99, tax_collected_marketplace=$4.06
#   CA: gross_sales=$75.00, tax_collected_marketplace=$7.13

from pathlib import Path

import pandas as pd
import pytest

FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture
def sample_tsv_path() -> Path:
    """Path to the sample SP-API TSV fixture."""
    return FIXTURES_DIR / "sample_tax_report.tsv"


@pytest.fixture
def sample_csv_path() -> Path:
    """Path to the sample manual CSV fixture."""
    return FIXTURES_DIR / "sample_manual_report.csv"


@pytest.fixture
def normalized_tsv_df(sample_tsv_path: Path) -> pd.DataFrame:
    """SP-API TSV loaded through the normalizer."""
    from amazon_taxes.loaders import load_sp_api_tsv

    return load_sp_api_tsv(sample_tsv_path)


@pytest.fixture
def normalized_csv_df(sample_csv_path: Path) -> pd.DataFrame:
    """Manual CSV loaded through the normalizer."""
    from amazon_taxes.loaders import load_manual_csv

    return load_manual_csv(sample_csv_path)


@pytest.fixture
def tmp_data_dir(tmp_path: Path) -> Path:
    """Temporary directory simulating the data/ cache."""
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    return data_dir
