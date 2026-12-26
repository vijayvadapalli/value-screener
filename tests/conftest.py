"""Shared test setup: no test may reach Yahoo or Screener.in, read the real price database, or write the app's real
data folders."""
import tempfile
from pathlib import Path

import pytest

from valuescreen import growth_data, pricedb
from valuescreen.site import out

# Test files load their frozen fixture companies at import time, before any fixture runs, and load_companies puts the
# stored closes over the file prices. Point it at an empty folder now, so those loads keep the fixtures' own prices.
pricedb.DB = Path(tempfile.mkdtemp(prefix="vs-test-prices-")) / "prices.sqlite"


@pytest.fixture(autouse=True)
def no_network_fetches(monkeypatch):
    monkeypatch.setattr(growth_data, "collect", lambda entries, *args, **kwargs: {})


@pytest.fixture(autouse=True)
def site_data_in_a_temporary_folder(tmp_path, monkeypatch):
    """Reports a test runs write their site data (web/data/, web/data-private/) under tmp_path, never over the real
    pages. A test that checks those files sets out.PUBLIC / out.PRIVATE itself."""
    monkeypatch.setattr(out, "PUBLIC", tmp_path / "site-data")
    monkeypatch.setattr(out, "PRIVATE", tmp_path / "site-data-private")


@pytest.fixture(autouse=True)
def price_database_in_a_temporary_folder(tmp_path, monkeypatch):
    """The real output/prices.sqlite holds today's closes, which load_companies would put over the frozen fixture
    prices. Tests get an empty one under tmp_path instead; a test that needs prices fills it or sets pricedb.DB."""
    monkeypatch.setattr(pricedb, "DB", tmp_path / "prices.sqlite")
