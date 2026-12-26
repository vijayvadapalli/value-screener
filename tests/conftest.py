"""Shared test setup: no test may reach Yahoo or Screener.in, or write the app's real data folders."""
import pytest

from valuescreen import growth_data
from valuescreen.site import out


@pytest.fixture(autouse=True)
def no_network_fetches(monkeypatch):
    monkeypatch.setattr(growth_data, "collect", lambda entries, *args, **kwargs: {})


@pytest.fixture(autouse=True)
def site_data_in_a_temporary_folder(tmp_path, monkeypatch):
    """Reports a test runs write their site data (web/data/, web/data-private/) under tmp_path, never over the real
    pages. A test that checks those files sets out.PUBLIC / out.PRIVATE itself."""
    monkeypatch.setattr(out, "PUBLIC", tmp_path / "site-data")
    monkeypatch.setattr(out, "PRIVATE", tmp_path / "site-data-private")
